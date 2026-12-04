"""Compose the selected v1 controller and a separately validated sprint expert."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import torch
import yaml

from export_mixture import build_bundle, build_expert
from sprint_search import SprintAdapter
from iterations.stride_control.sprint import SprintBlend


def build_sprint_bundle(bundle):
    if bundle["format"] != "stride_sprint_composite_v1":
        raise ValueError("Unknown bundle format")
    sprint = bundle["sprint"]
    module = SprintBlend(build_bundle(bundle["baseline"]),
        SprintAdapter(build_expert(sprint["expert"]), **sprint["adapter"]), **bundle["gate"]).eval()
    for p in module.parameters():
        p.requires_grad_(False)
    return module


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", type=Path, required=True)
    ap.add_argument("--sprint", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--low", type=float, default=6.0)
    ap.add_argument("--high", type=float, default=7.0)
    ap.add_argument("--innovation-limit", type=float, default=0.0)
    ap.add_argument("--tilt-limit", type=float, default=0.0)
    ap.add_argument("--rate-limit", type=float, default=0.0)
    ap.add_argument("--recovery-speed", type=float, default=5.5)
    args = ap.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    baseline = torch.load(args.baseline / "final_weights.pt", map_location="cpu", weights_only=False)
    sprint = torch.load(args.sprint / "final_weights.pt", map_location="cpu", weights_only=False)
    if sprint["format"] != "stride_sprint_adapter_v1":
        raise ValueError("Expected an explicit sprint-adapter package")
    contract = yaml.safe_load((args.baseline / "deploy.yaml").read_text())
    other = yaml.safe_load((args.sprint / "deploy.yaml").read_text())
    # The physics and action mapping are inherited unchanged; expert-specific
    # export descriptors and command bounds may differ.
    for key in ("schema_version", "joint_names", "action_joint_order", "actions", "default_joint_pos",
                    "init_pos_z", "stiffness", "damping", "effort_limit", "actuator", "policy_dt",
                    "history_size", "history_length", "history_layout", "history_backfill_first_frame",
                    "num_one_step_obs", "raw_action_clip"):
        if key in contract or key in other:
            if contract.get(key) != other.get(key):
                raise ValueError(f"Incompatible physical contract: {key}")
    bundle = dict(format="stride_sprint_composite_v1", baseline=baseline, sprint=sprint,
                  gate=dict(low=args.low, high=args.high, innovation_limit=args.innovation_limit,
                      tilt_limit=args.tilt_limit, rate_limit=args.rate_limit,
                      recovery_speed=args.recovery_speed))
    module = build_sprint_bundle(bundle)
    scripted = torch.jit.script(copy.deepcopy(module))
    original = torch.jit.load(str(args.baseline / "final.pt")).eval()
    maximum = 0.0
    generator = torch.Generator().manual_seed(7602)
    with torch.inference_mode():
        for i in range(1024):
            if i % 64 == 0:
                module.reset(); scripted.reset(); original.reset()
            obs = torch.randn((1,360), generator=generator)
            obs[:, :18:3] = float(i % 11)-1.0
            obs[:, 357:360] = 0
            actual = scripted(obs)
            maximum = max(maximum, float((actual-module(obs)).abs().max()))
            # A separate baseline always advances and sees the same clamp.
            base_obs = obs.clone(); base_obs[:, :18:3].clamp_(max=7.0)
            base_action = original(base_obs)
            if float(obs[0,15]) <= args.low and not any((args.innovation_limit, args.tilt_limit, args.rate_limit)):
                torch.testing.assert_close(actual, base_action, rtol=1e-5, atol=1e-5)
            assert torch.isfinite(actual).all()
    scripted.reset()
    args.out.mkdir(parents=True)
    scripted.save(str(args.out / "final.pt"))
    torch.save(bundle, args.out / "final_weights.pt")
    contract["twist_command"]["lin_vel_x"][1] = 8.0
    contract["sprint_gate"] = {**bundle["gate"], "baseline_forward_command_clamp":7.0,
        "pose_fallback_full_magnitude": .03, "adapter":sprint["adapter"]}
    contract["policy_state"]["kind"] = "four_experts_with_independent_heading_filters"
    (args.out / "deploy.yaml").write_text(yaml.safe_dump(contract, sort_keys=False))
    (args.out / "agent.yaml").write_text(yaml.safe_dump({"format":bundle["format"],
        "architecture":"preserved three-expert v1 controller plus adapted sprint expert",
        "gate":bundle["gate"], "sprint_adapter":sprint["adapter"],
        "source_agent_parameters":"Retained in each source expert package; top-level descriptor is derived."}, sort_keys=False))
    (args.out / "manifest.json").write_text(json.dumps({"status":"candidate_requires_validation",
        "baseline_sha256":hashlib.sha256((args.baseline / "final.pt").read_bytes()).hexdigest(),
        "sprint_sha256":hashlib.sha256((args.sprint / "final.pt").read_bytes()).hexdigest(),
        "policy_sha256":hashlib.sha256((args.out / "final.pt").read_bytes()).hexdigest(),
        "weights_sha256":hashlib.sha256((args.out / "final_weights.pt").read_bytes()).hexdigest(),
        "verification_inputs":1024, "maximum_action_error":maximum}, indent=2))
    print(args.out / "final.pt")


if __name__ == "__main__":
    main()
