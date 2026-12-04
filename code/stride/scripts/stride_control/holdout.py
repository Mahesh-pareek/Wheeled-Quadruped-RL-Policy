import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from benchmark import evaluate_one, scorecard


def cases(seeds=(137, 271, 409, 557, 683), extended=False):
    result = []
    for seed in seeds:
        result.append(scorecard._job(f"holdout_jitter_{seed}", "dash", 5.5, 35,
            seed=seed, initial_joint_jitter=0.025, steer=False, stand=0.0, ramp=0.0, stop_at_x=100.0))
        result.append(scorecard._job(f"holdout_noise_delay_{seed}", "dash", 5.5, 35,
            seed=seed, initial_joint_jitter=0.01, noise=True, delay_ticks=1, steer=True, stop_at_x=100.0))
        if extended:
            for lateral, yaw in [(-0.5, 0), (0.5, 0), (0, -1), (0, 1)]:
                result.append(scorecard._job(f"holdout_control_{lateral}_{yaw}_{seed}", "track", 0.0, 8,
                    seed=seed, initial_joint_jitter=0.015, noise=True, delay_ticks=1,
                    vy=lateral, wz_events=[(0, 8, yaw)]))
            for name, pos in [("front_left", (0.07, 0.07, 0.14)), ("rear_right", (-0.07, -0.07, 0.14))]:
                result.append(scorecard._job(f"holdout_loaded_{name}_{seed}", "dash", 5.5, 35,
                    seed=seed, initial_joint_jitter=0.025, steer=False, stand=0.0, ramp=0.0,
                    payload_kg=5.0, payload_pos=pos, stop_at_x=100.0))
    for speed in (0.0, 2.0):
        for pose in [(-0.1, 0, 0), (0.03, 0, 0), (0, -0.12, 0), (0, 0.12, 0),
                     (0, 0, -0.1), (0, 0, 0.1)]:
            result.append(scorecard._job(f"holdout_pose_v{speed}_{pose}", "track", speed, 8, pose=pose))
    result.append(scorecard._job("gait_at_5.5", "dash", 5.5, 30, gait_diagnostics=True,
        steer=False, stand=0.0, ramp=0.0, stop_at_x=100.0))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--policies", nargs="+", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--seeds", type=int, nargs="+", default=[137, 271, 409, 557, 683])
    parser.add_argument("--extended", action="store_true")
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    args.out.mkdir(parents=True)
    jobs = cases(args.seeds, args.extended)
    for terrain in {job["terrain"] for job in jobs}:
        scorecard._scene_path(terrain)
    metadata = {"policy_hashes": {p.parent.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in args.policies},
                "script_hashes": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in (Path(__file__), Path(scorecard.__file__))},
                "lane_half_m": 5.0, "cases": jobs,
                "note": "Stochastic starting-state/noise validation. Pose probes may repeat earlier selection cases; not every deterministic case is an untouched holdout."}
    (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pending = [pool.submit(evaluate_one, str(policy.resolve()), job, 5.0)
                   for policy in args.policies for job in jobs]
        for future in as_completed(pending):
            row = future.result()
            rows.append(row)
            with (args.out / "runs.jsonl").open("a") as stream:
                stream.write(json.dumps(row, allow_nan=False) + "\n")
            print(json.dumps({k: row.get(k) for k in ("policy", "name", "fell", "fall_reason", "dash_time",
                "lost_lane", "top_forward_1s_mps", "track_score")}), flush=True)
    (args.out / "summary.json").write_text(json.dumps({"runs": rows}, indent=2) + "\n")


if __name__ == "__main__":
    main()
