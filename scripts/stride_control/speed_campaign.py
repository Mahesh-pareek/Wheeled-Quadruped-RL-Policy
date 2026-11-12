"""Versioned candidate packaging and matched, unchanged-physics speed tests."""
import argparse
import copy
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import mujoco
import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.stride_control.export_traction import build_traction, describe_composition
from scripts.stride_control.export_mixture import expert_spec
from iterations.stride_control.policy import add_integral_gain
import scorecard_dhav1w as sc


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def candidate(source, destination, config):
    if destination.exists():
        raise FileExistsError(destination)
    bundle = torch.load(source / "final_weights.pt", map_location="cpu", weights_only=False)
    if bundle["format"] != "stride_traction_policy_v1":
        raise ValueError("Expected the preserved v2 expert bundle")
    contract = yaml.safe_load((source / "deploy.yaml").read_text())
    if config.get('expert_name'):
        name=config['expert_name']
        spec=bundle['baseline']['control'] if name=='control' else bundle[name]
        bundle['sprint']=dict(format='stride_sprint_adapter_v1',expert=copy.deepcopy(spec),adapter={})
    if "sprint_source" in config:
        spec, other = expert_spec(Path(config["sprint_source"]))
        for key in ("joint_names", "actions", "default_joint_pos", "actuator", "policy_dt", "history_layout"):
            if contract.get(key) != other.get(key):
                raise ValueError("Sprint contract differs: " + key)
        bundle["sprint"] = dict(format="stride_sprint_adapter_v1", expert=spec, adapter={})
    if "recovery_source" in config:
        recovery, other = expert_spec(Path(config["recovery_source"]))
        for key in ("joint_names", "actions", "default_joint_pos", "actuator", "stiffness", "damping",
                    "effort_limit", "policy_dt", "history_layout"):
            if contract.get(key) != other.get(key):
                raise ValueError("Recovery contract differs: " + key)
        bundle["recovery"] = recovery
    bundle["sprint"]["adapter"].update(config.get("adapter", {}))
    if "feasible_targets" in config:
        bundle["feasible_targets"] = config["feasible_targets"]
    if "recovery_targets" in config:
        bundle["recovery_targets"] = config["recovery_targets"]
    if "whole_targets" in config:
        bundle["whole_targets"] = config["whole_targets"]
    classifier_sha256 = None
    if "classifier_source" in config:
        classifier_path = Path(config["classifier_source"])
        classifier = torch.load(classifier_path, map_location="cpu", weights_only=False)
        if classifier.get("format") != "stride_traction_ensemble_v1" or len(classifier["models"]) != 3:
            raise ValueError("Expected a three-model traction ensemble")
        if config.get("preserve_grip_classifier"):
            bundle.setdefault("grip_classifier", copy.deepcopy(bundle["classifier"]))
        bundle["classifier"] = classifier
        classifier_sha256 = sha(classifier_path)
    bundle["gate"].update(config.get("gate", {}))
    spec = bundle["sprint"]["expert"]
    if config.get("heading_gain", 0):
        add_integral_gain(spec["weights"], float(config["heading_gain"]))
        spec["export"]["integral_gain_added"] += float(config["heading_gain"])
    if "symmetry" in config:
        spec["export"]["symmetry_weight"] = float(config["symmetry"])
    if "tau_i" in config:
        spec["state"]["tau_i_s"] = float(config["tau_i"])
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
        raise ValueError(f"Export mismatch: {error}")
    destination.mkdir(parents=True)
    scripted.reset()
    scripted.save(str(destination / "final.pt"))
    torch.save(bundle, destination / "final_weights.pt")
    contract = describe_composition(contract, bundle)
    ceiling = float(bundle["sprint"]["adapter"].get("command_ceiling", 0.))
    contract["twist_command"]["lin_vel_x"][1] = min(9.5, ceiling) if ceiling > 0. else 9.5
    contract["experimental_command_envelope"] = "Candidate only; passing a larger command does not establish safe achieved speed."
    (destination / "deploy.yaml").write_text(yaml.safe_dump(contract, sort_keys=False))
    agent = yaml.safe_load((source / "agent.yaml").read_text())
    agent.update(gate=bundle["gate"], classifier_ensemble=len(bundle["classifier"]["models"]),
                 grip_classifier_ensemble=len(bundle.get("grip_classifier", {}).get("models", [])))
    (destination / "agent.yaml").write_text(yaml.safe_dump(agent, sort_keys=False))
    (destination / "manifest.json").write_text(json.dumps(dict(
        source_policy_sha256=sha(source / "final.pt"), config=config,
        policy_sha256=sha(destination / "final.pt"), weights_sha256=sha(destination / "final_weights.pt"),
        classifier_sha256=classifier_sha256,
        recovery_policy_sha256=bundle.get("recovery", {}).get("source_policy_sha256"),
        maximum_export_error=error, export_inputs=128, status="experimental_requires_validation"), indent=2) + "\n")
    return destination / "final.pt"


def run_one(policy, job):
    sc.LANE_HALF = 5.0
    sc._init_worker(str(policy))
    row = sc.run_episode(job)
    contract = yaml.safe_load(policy.with_name("deploy.yaml").read_text())
    row.update(policy=str(policy.relative_to(ROOT)), policy_sha256=sha(policy), job=job,
               within_forward_command_range=contract["twist_command"]["lin_vel_x"][0] <= job["cmd_vx"] <= contract["twist_command"]["lin_vel_x"][1])
    row["accepted_dash"] = bool(not row["fell"] and not row.get("lost_lane") and row.get("dash_time"))
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=Path("submission"))
    p.add_argument("--configs", type=Path)
    p.add_argument("--policies", nargs="+", type=Path)
    p.add_argument("--jobs", type=Path)
    p.add_argument("--commands", nargs="+", type=float, default=[8.5])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    torch.set_num_threads(1)
    args.out.mkdir(parents=True, exist_ok=False)
    configs = json.loads(args.configs.read_text()) if args.configs else []
    policies = [candidate(args.source, args.out / "packages" / f"candidate_{i:03d}", c)
                for i, c in enumerate(configs)]
    policies.extend(args.policies or [])
    if not policies:
        raise ValueError("No policies or configs")
    jobs = (json.loads(args.jobs.read_text()) if args.jobs else [sc._job(
        f"nominal_cmd{command:g}", "dash", command, 25., stand=0., ramp=0., steer=False,
        stop_at_x=100., gait_diagnostics=True, guard_diagnostics=True) for command in args.commands])
    for terrain in {job["terrain"] for job in jobs}:
        sc._scene_path(terrain)
    metadata = dict(torch=torch.__version__, mujoco=mujoco.__version__, jobs=jobs,
        robot_sha256=sha(sc.SCENE_DIR / "dhav1w.xml"), evaluation_sha256=sha(sc.__file__),
        policies={str(p): sha(p) for p in policies}, lane_half_m=5., configs=configs,
        target="8.5 m/s last-four-second world-forward mean with a completed safe 100 m; peak and whole-course average separate")
    (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    start = time.monotonic()
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pending = [pool.submit(run_one, policy.resolve(), job) for policy in policies for job in jobs]
        for f in as_completed(pending):
            row = f.result()
            rows.append(row)
            with (args.out / "runs.jsonl").open("a") as out:
                out.write(json.dumps(row, allow_nan=False) + "\n")
            print(json.dumps({k: row.get(k) for k in ("policy", "name", "accepted_dash", "steady_forward_world_mps",
                "dash_avg_v", "top_forward_1s_mps", "fell", "fall_reason", "max_abs_y")}), flush=True)
    (args.out / "summary.json").write_text(json.dumps(dict(runs=rows, elapsed_s=time.monotonic()-start), indent=2) + "\n")


if __name__ == "__main__":
    main()
