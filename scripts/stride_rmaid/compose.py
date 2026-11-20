"""Build PR #14-format compositions from driver packages.

``compose(base, slots, out)`` takes a PR #14 bundle package (``lineage/stride_control_v3/submission`` for v3,
``lineage/stride_control_v3/frozen_v2`` for v2), swaps in new drivers and writes
a complete deployable package (final.pt, final_weights.pt, deploy.yaml,
agent.yaml, manifest.json). Pose, classifiers, gate settings and the sprint
adapter are kept exactly as in the base, so every variant is composed the same way.

slots: {"control": pkg, "robust": pkg, "sprint": pkg, "recovery": pkg}; each pkg
is a driver package written by scripts/stride_control/export.py.
"""
import copy
import hashlib
import json
import sys
from pathlib import Path

import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "stride_control"))
from scripts.stride_control.export_mixture import expert_spec  # noqa: E402
from scripts.stride_control.export_traction import build_traction, describe_composition  # noqa: E402


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compose(base, slots, out):
    base, out = Path(base), Path(out)
    if out.exists():
        raise FileExistsError(out)
    bundle = torch.load(base / "final_weights.pt", map_location="cpu", weights_only=False)
    if bundle["format"] != "stride_traction_policy_v1":
        raise ValueError("Expected a PR #14 traction bundle")
    contract = yaml.safe_load((base / "deploy.yaml").read_text())
    sources = {}
    for slot, package in slots.items():
        spec, other = expert_spec(Path(package))
        for key in ("joint_names", "actions", "default_joint_pos", "policy_dt", "history_layout"):
            if contract.get(key) != other.get(key):
                raise ValueError(f"{slot}: deploy contract differs at {key}")
        if slot == "control":
            bundle["baseline"]["control"] = spec
        elif slot == "sprint":
            bundle["sprint"]["expert"] = spec
        elif slot in ("robust", "recovery"):
            if slot == "recovery" and "recovery" not in bundle:
                raise ValueError("Base bundle has no recovery slot")
            bundle[slot] = spec
        else:
            raise ValueError(f"Unknown slot {slot}")
        sources[slot] = dict(package=str(package), policy_sha256=spec["source_policy_sha256"])
    model = build_traction(bundle)
    scripted = torch.jit.script(copy.deepcopy(model)).eval()
    generator = torch.Generator().manual_seed(8511)
    error = 0.0
    with torch.inference_mode():
        for i in range(128):
            if i % 32 == 0:
                model.reset(); scripted.reset()
            obs = torch.randn(1, 360, generator=generator)
            error = max(error, float((model(obs) - scripted(obs)).abs().max()))
    if error > 1e-5:
        raise ValueError(f"TorchScript mismatch {error}")
    out.mkdir(parents=True)
    scripted.reset()
    scripted.save(str(out / "final.pt"))
    torch.save(bundle, out / "final_weights.pt")
    (out / "deploy.yaml").write_text(yaml.safe_dump(describe_composition(contract, bundle), sort_keys=False))
    agent = yaml.safe_load((base / "agent.yaml").read_text())
    (out / "agent.yaml").write_text(yaml.safe_dump(agent, sort_keys=False))
    (out / "manifest.json").write_text(json.dumps(dict(
        base=str(base), base_policy_sha256=sha(base / "final.pt"), replaced=sources,
        policy_sha256=sha(out / "final.pt"), weights_sha256=sha(out / "final_weights.pt"),
        maximum_export_error=error, status="rmaid composition; requires evaluation"), indent=2) + "\n")
    return out / "final.pt"
