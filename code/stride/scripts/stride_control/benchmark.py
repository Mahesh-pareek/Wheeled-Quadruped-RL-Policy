import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "analysis" / "stride_control" / "matplotlib"))
import scorecard_dhav1w as scorecard


def evaluate_one(policy, job, lane):
    scorecard.LANE_HALF = lane
    scorecard._init_worker(policy)
    result = scorecard.run_episode(job)
    result["policy"] = Path(policy).parent.name
    result["job"] = job
    result["lane_contained_5m"] = result["max_abs_y"] <= 5.0
    contract = yaml.safe_load(Path(policy).with_name("deploy.yaml").read_text())
    bounds = contract["twist_command"]
    commands = {"lin_vel_x": [job["cmd_vx"]] + [event[2] for event in job.get("vx_events", [])], "lin_vel_y": [job.get("vy", 0.0)],
                "ang_vel_z": [0.0] + [event[2] for event in job.get("wz_events", [])]}
    result["within_declared_command_range"] = all(
        bounds[key][0] <= value <= bounds[key][1] for key, values in commands.items() for value in values)
    for pose_value in ([job["pose"]] if "pose" in job else []) + [event[2] for event in job.get("pose_events", [])]:
        result["within_declared_command_range"] = result["within_declared_command_range"] and all(
            contract["pose_command"][key][0] <= value <= contract["pose_command"][key][1]
            for key, value in zip(("height_range", "pitch_range", "roll_range"), pose_value))
        conditional = contract.get("conditional_command_limits", {}).get("nonzero_pose")
        if pose_value[0] < 0 or pose_value[1] != 0 or pose_value[2] != 0:
            conditional = contract.get("conditional_command_limits", {}).get("crouch_pitch_roll", conditional)
        if conditional and any(value != 0 for value in pose_value):
            result["within_declared_command_range"] = result["within_declared_command_range"] and all(
                conditional[key][0] <= value <= conditional[key][1] for key, values in commands.items() for value in values)
    result["command_range_note"] = "Diagnostic only outside the package's declared command envelope"
    return result


def jobs(mode, commands, seeds):
    result = []
    if mode == "pose":
        for seed in seeds:
            for speed in (0.0, 2.0, 5.5):
                for pose in [(-0.1, 0, 0), (-0.03, 0, 0), (0.03, 0, 0), (0, 0.04, 0), (0, 0, -0.03),
                             (0, -0.12, 0), (0, 0.12, 0), (0, 0, -0.1), (0, 0, 0.1), (-0.05, 0.08, -0.05)]:
                    result.append(scorecard._job(f"pose_v{speed}_{pose}_s{seed}", "track", speed, 8, pose=pose, seed=seed))
            for speed in (1.0, 5.5):
                result.append(scorecard._job(f"pose_transition_v{speed}_s{seed}", "pose_transition", speed, 20,
                    seed=seed, pose_events=[(0, 4, [0, 0, 0]), (4, 8, [-0.1, 0, 0]),
                    (8, 12, [0, 0, 0]), (12, 16, [0, 0.12, 0]), (16, 20, [0, 0, 0])]))
        return result
    if mode == "control":
        for seed in seeds:
            for vx, vy, yaw in [(v, 0, 0) for v in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0)] + [
                    (0, -0.5, 0), (0, 0.5, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (1, 0, -0.5), (1, 0, 0.5)]:
                result.append(scorecard._job(f"control_{vx}_{vy}_{yaw}_s{seed}", "track", vx, 8,
                    seed=seed, vy=vy, wz_events=[(0, 8, yaw)]))
            for vx, vy, yaw in [(1, 0, 0), (0, 0, 1), (0, 0.5, 0)]:
                result.append(scorecard._job(f"control_loaded_{vx}_{vy}_{yaw}_s{seed}", "track", vx, 8,
                    seed=seed, vy=vy, wz_events=[(0, 8, yaw)], payload_kg=5.0, payload_pos=(0.07, 0.07, 0.14)))
            result.append(scorecard._job(f"control_transitions_s{seed}", "transition", 0.0, 16,
                seed=seed, stand=0.0, ramp=0.0, vx_events=[(0, 4, 0), (4, 8, 2), (8, 12, 0), (12, 16, -1)]))
        return result
    for seed in seeds:
        for command in commands:
            result.append(scorecard._job(f"flat_v{command}_s{seed}", "dash", command, 30,
                seed=seed, steer=False, stand=0.0, ramp=0.0, stop_at_x=100.0))
        for mass, pos, name in [(5.0, (0, 0, 0.14), "center"),
                                (5.0, (0.07, 0.07, 0.14), "offset")]:
            result.append(scorecard._job(f"payload_{name}_s{seed}", "dash", 5.5, 35,
                seed=seed, steer=False, stand=0.0, ramp=0.0, stop_at_x=100.0,
                payload_kg=mass, payload_pos=pos))
        for yaw in (-0.5, 0.5):
            result.append(scorecard._job(f"yaw_{yaw}_s{seed}", "yaw", 5.5, 8,
                seed=seed, steer=False, wz_events=[(3.0, 7.0, yaw)]))
        for vx, vy, wz in [(0, 0, 0), (0, 0, 1), (0, 0, -1), (-0.5, 0, 0), (1, 0, 0)]:
            result.append(scorecard._job(f"track_{vx}_{vy}_{wz}_s{seed}", "track", vx, 6,
                seed=seed, vy=vy, wz_events=[(0.0, 6.0, wz)]))
        if mode in ("robust", "blend"):
            for yaw in (-0.5, 0.5):
                result.append(scorecard._job(f"loaded_yaw_{yaw}_s{seed}", "yaw", 5.5, 8,
                    seed=seed, payload_kg=5.0, payload_pos=(0.07, 0.07, 0.14),
                    wz_events=[(3.0, 7.0, yaw)]))
            result.append(scorecard._job(f"initial_jitter_s{seed}", "dash", 5.5, 35,
                seed=seed, initial_joint_jitter=0.01, steer=False, stop_at_x=100.0))
            result.append(scorecard._job(f"stop_restart_s{seed}", "transition", 0.0, 14,
                seed=seed, stand=0.0, ramp=0.0,
                vx_events=[(0, 2, 0.0), (2, 6, 5.5), (6, 10, 0.0), (10, 14, 1.0)]))
            result.append(scorecard._job(f"payload_offset_opposite_s{seed}", "dash", 5.5, 35,
                seed=seed, steer=False, stand=0.0, ramp=0.0, stop_at_x=100.0,
                payload_kg=5.0, payload_pos=(-0.07, -0.07, 0.14)))
            for lateral in (-0.5, 0.5):
                result.append(scorecard._job(f"lateral_{lateral}_s{seed}", "track", 0.0, 8,
                    seed=seed, vy=lateral))
            for mu in (0.25, 0.4):
                result.append(scorecard._job(f"friction_{mu}_s{seed}", "dash", 5.5, 35,
                    seed=seed, mu=mu, steer=True, stop_at_x=100.0))
            result.append(scorecard._job(f"rough_s{seed}", "dash", 5.5, 40,
                seed=seed, terrain="lane:0.1", steer=True, stop_at_x=100.0))
            for direction in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]:
                result.append(scorecard._job(f"push_{direction}_s{seed}", "push", 5.5, 8,
                    seed=seed, push=(4.0, direction)))
            result.append(scorecard._job(f"noisy_delay_s{seed}", "dash", 5.5, 35,
                seed=seed, steer=True, noise=True, delay_ticks=1, stop_at_x=100.0))
        if mode == "blend":
            for speed in (1.5, 2.0, 2.25, 2.5, 3.0):
                for yaw in (0.0, 0.5):
                    result.append(scorecard._job(f"blend_v{speed}_yaw{yaw}_s{seed}", "track", speed, 8,
                        seed=seed, wz_events=[(0, 8, yaw)]))
            for mass in (0.0, 5.0):
                result.append(scorecard._job(f"blend_transitions_load{mass}_s{seed}", "transition", 0.0, 24,
                    seed=seed, stand=0.0, ramp=0.0, payload_kg=mass, payload_pos=(0.07, 0.07, 0.14),
                    vx_events=[(0, 3, 0), (3, 6, 1), (6, 9, 2.25), (9, 12, 5.5),
                               (12, 15, 2.25), (15, 18, 1), (18, 21, 0), (21, 24, -0.5)]))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--policies", nargs="+", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--commands", nargs="+", type=float, default=[5.5, 6.5])
    parser.add_argument("--seeds", nargs="+", type=int, default=[42])
    parser.add_argument("--mode", choices=["triage", "robust", "blend", "control", "pose"], default="triage")
    parser.add_argument("--lane", type=float, default=20.0)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(f"Refusing to overwrite {args.out}")
    args.out.mkdir(parents=True)
    cases = jobs(args.mode, args.commands, args.seeds)
    for terrain in {job["terrain"] for job in cases}:
        scorecard._scene_path(terrain)
    import mujoco
    import torch
    metadata = {"mode": args.mode, "commands": args.commands, "seeds": args.seeds,
        "lane_half_m": args.lane, "seed_note": "Nominal deterministic cases do not randomize initial state; seeds vary only explicitly noisy or initial-jitter cases.",
        "mujoco": mujoco.__version__, "torch": torch.__version__,
        "evaluation_source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [Path(__file__), ROOT / "scripts" / "scorecard_dhav1w.py"]},
        "robot_sha256": hashlib.sha256((scorecard.SCENE_DIR / "dhav1w.xml").read_bytes()).hexdigest(),
        "policies": {p.parent.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in args.policies}}
    (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    start = time.monotonic()
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pending = {pool.submit(evaluate_one, str(policy.resolve()), case, args.lane):
                   (policy.parent.name, case["name"]) for policy in args.policies for case in cases}
        for future in as_completed(pending):
            policy, case = pending[future]
            try:
                row = future.result()
            except Exception as error:
                row = {"policy": policy, "name": case, "evaluation_error": repr(error)}
            rows.append(row)
            with (args.out / "runs.jsonl").open("a") as output:
                output.write(json.dumps(row, allow_nan=False) + "\n")
            print(json.dumps({key: row.get(key) for key in ["policy", "name", "dash_time", "top_forward_1s_mps",
                "terminal_lateral_m", "fell", "fall_reason", "yaw_score", "track_score", "evaluation_error"]}), flush=True)
    (args.out / "summary.json").write_text(json.dumps({"elapsed_s": time.monotonic() - start, "runs": rows}, indent=2) + "\n")
    if any("evaluation_error" in row for row in rows):
        raise SystemExit("Some evaluations failed; inspect runs.jsonl")


if __name__ == "__main__":
    main()
