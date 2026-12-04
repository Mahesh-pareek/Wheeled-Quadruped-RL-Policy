"""Screen output adaptations using unchanged, independent evaluation physics."""
import argparse
import copy
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from iterations.stride_control.sprint import SprintAdapter
from export_mixture import expert_spec, build_expert
import scorecard_dhav1w as sc


def package(source, dest, cfg, symmetry=0.5):
    spec, contract = expert_spec(source)
    spec["export"]["symmetry_weight"] = symmetry
    spec["state"]["yaw_rate_blend"] = 1.0
    module = SprintAdapter(build_expert(spec), **cfg).eval()
    for p in module.parameters():
        p.requires_grad_(False)
    scripted = torch.jit.script(copy.deepcopy(module))
    generator = torch.Generator().manual_seed(85217)
    maximum = 0.0
    with torch.inference_mode():
        for i in range(128):
            if i % 32 == 0:
                module.reset(); scripted.reset()
            obs = torch.randn(1, 360, generator=generator)
            maximum = max(maximum, float((module(obs) - scripted(obs)).abs().max()))
    if maximum > 1e-5:
        raise ValueError(f"Sprint export differs: {maximum}")
    dest.mkdir(parents=True, exist_ok=False)
    scripted.reset()
    scripted.save(str(dest / "final.pt"))
    torch.save({"format": "stride_sprint_adapter_v1", "expert": spec, "adapter": cfg}, dest / "final_weights.pt")
    ceiling = float(cfg.get("command_ceiling", 0.))
    contract["twist_command"]["lin_vel_x"][1] = min(9.5, ceiling) if ceiling > 0. else 9.5
    contract["sprint_adapter"] = {"parameters": cfg, "symmetry": symmetry,
        "status": "experimental; command envelope requires validation", "physics": "unchanged"}
    (dest / "deploy.yaml").write_text(yaml.safe_dump(contract, sort_keys=False))
    (dest / "agent.yaml").write_text((source / "agent.yaml").read_text())
    (dest / "manifest.json").write_text(json.dumps({"source_sha256": spec["source_policy_sha256"],
        "parameters": cfg, "symmetry": symmetry, "maximum_export_error": maximum, "export_inputs": 128,
        "policy_sha256": hashlib.sha256((dest / "final.pt").read_bytes()).hexdigest()}, indent=2))
    return dest / "final.pt"


def rollout(policy, job):
    sc.LANE_HALF = 5.0
    sc._init_worker(str(policy))
    row = sc.run_episode(job)
    row.update(policy=policy.parent.name, policy_path=str(policy.resolve().relative_to(ROOT)), job=job)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--count", type=int, default=48)
    ap.add_argument("--configs", type=Path)
    ap.add_argument("--qualify", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    args.out.mkdir(parents=True)
    sc._scene_path("flat")
    rng = np.random.default_rng(7601)
    configs = [{}]
    for gain in (0.8, 0.9, 1.1, 1.2):
        configs += [{"thigh_gain": gain}, {"calf_gain": gain}]
    for bias in (-0.12, -0.06, 0.06, 0.12):
        configs += [{"calf_bias": bias}, {"thigh_bias": bias}]
    for gain in (0.85, 1.15, 1.3):
        configs += [{"wheel_gain": gain}, {"command_gain": gain}]
    while len(configs) < args.count:
        configs.append(dict(thigh_gain=float(rng.uniform(.85, 1.15)), calf_gain=float(rng.uniform(.85, 1.15)),
            thigh_bias=float(rng.uniform(-.08, .08)), calf_bias=float(rng.uniform(-.1, .1)),
            command_gain=float(rng.uniform(.9, 1.15)), wheel_gain=float(rng.uniform(.9, 1.15))))
    if args.configs:
        configs = json.loads(args.configs.read_text())
    paths = [package(args.source, args.out / "packages" / f"candidate_{i:03d}", cfg)
             for i, cfg in enumerate(configs[:args.count])]
    if args.qualify:
        from qualify_sprint import cases
        selected_cases = [j for j in cases() if j["name"] in ("nominal_immediate", "noise_delay_1601", "noise_delay_1801", "rough_fast")]
    else:
        selected_cases = [sc._job("nominal_immediate", "dash", 8.0, 18, stand=0.0, ramp=0.0, steer=False, stop_at_x=100.0)]
    for terrain in {j["terrain"] for j in selected_cases}: sc._scene_path(terrain)
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fs = [pool.submit(rollout, p, job) for p in paths for job in selected_cases]
        for f in as_completed(fs):
            r = f.result(); rows.append(r)
            with (args.out / "runs.jsonl").open("a") as out:
                out.write(json.dumps(r) + "\n")
            print(json.dumps({k:r.get(k) for k in ("policy", "name", "steady_forward_world_mps", "steady_vx", "fell", "lost_lane", "dash_time", "max_abs_y")}), flush=True)
    (args.out / "summary.json").write_text(json.dumps({"runs":rows, "configs":configs[:args.count]}, indent=2))


if __name__ == "__main__":
    main()
