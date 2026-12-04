import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mujoco
import torch

from benchmark import evaluate_one, scorecard


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--policies", type=Path, nargs="+", required=True)
    parser.add_argument("--command", type=float, default=5.5)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    args.out.mkdir(parents=True)
    jobs = [scorecard._job("operating_command", "ladder", args.command, 11.5, steer=True)]
    jobs += scorecard.main_jobs(args.command, quick=False)
    for terrain in {j["terrain"] for j in jobs}:
        scorecard._scene_path(terrain)
    results = []
    for policy in args.policies:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(evaluate_one, str(policy.resolve()), job, 5.0) for job in jobs]
            rows = [future.result() for future in futures]
        summary = scorecard.score(rows[0], rows[1:])
        scored = [r for r in rows[1:] if r.get("score_included", True)]
        summary.update(policy=policy.parent.name, policy_sha256=hashlib.sha256(policy.read_bytes()).hexdigest(),
            strict_safety_pass=not any(r["fell"] for r in scored),
            all_scored_dashes_complete=all(r.get("dash_time") and not r["lost_lane"] and not r["fell"]
                for r in scored if r["kind"] == "dash"),
            outside_declared_range=[r["name"] for r in scored if not r["within_declared_command_range"]],
            evaluation_command=args.command, lane_half_m=5.0,
            protocol="Full repository battery at one fixed shared command, rather than individually selected ladder commands",
            notice="Team technical proxy, not the organizer's hidden score; original score exclusions remain visible per case",
            mujoco=mujoco.__version__, torch=torch.__version__,
            evaluation_source_sha256=hashlib.sha256(Path(scorecard.__file__).read_bytes()).hexdigest(),
            robot_sha256=hashlib.sha256((scorecard.SCENE_DIR / "dhav1w.xml").read_bytes()).hexdigest())
        (args.out / f"{policy.parent.name}.json").write_text(json.dumps({"summary": summary, "runs": rows}, indent=2) + "\n")
        results.append(summary)
        print(json.dumps(summary), flush=True)
    (args.out / "summary.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
