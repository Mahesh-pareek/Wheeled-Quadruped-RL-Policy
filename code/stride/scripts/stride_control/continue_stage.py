"""Continue only from a parent checkpoint that passed its two speed smoke tests."""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def choose_parent(summary, minimum_speed):
    grouped = {}
    for row in json.loads(summary.read_text())["runs"]:
        grouped.setdefault(row["policy"], []).append(row)
    eligible = []
    for policy, rows in grouped.items():
        if {float(row["cmd_vx"]) for row in rows} != {8.5, 9.5}:
            continue
        if not all(row["accepted_dash"] and not row.get("self_collision", False) for row in rows):
            continue
        score = min(row["steady_forward_world_mps"] for row in rows)
        if score >= minimum_speed:
            eligible.append((score, policy, rows))
    if not eligible:
        raise RuntimeError("No parent checkpoint passes the explicit speed/safety gate; continuation stopped")
    score, policy, rows = max(eligible, key=lambda item: item[0])
    return Path(policy).parent, dict(policy=policy, minimum_sustained_mps=score, runs=rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--iterations", type=int, required=True)
    parser.add_argument("--envs", type=int, required=True)
    parser.add_argument("--minimum-speed", type=float, default=7.3)
    parser.add_argument("--select-only", action="store_true")
    args = parser.parse_args()
    if any(Path(value).name != value for value in (args.parent, args.name)):
        raise ValueError("Stage names must be single path components")
    summary = Path("analysis/stride_control/training") / args.parent / "triage/summary.json"
    package, selection = choose_parent(summary, args.minimum_speed)
    if args.select_only:
        print(json.dumps(selection))
        return
    record = Path("job_logs") / f"selection_{args.name}.json"
    with record.open("x") as stream:
        json.dump(dict(parent_stage=args.parent, minimum_speed_gate=args.minimum_speed,
                       selection=selection), stream, indent=2)
    subprocess.run([sys.executable, "scripts/stride_control/stage.py", "--source",
                    str(package / "final_weights.pt"), "--name", args.name,
                    "--iterations", str(args.iterations), "--envs", str(args.envs)], check=True)


if __name__ == "__main__":
    main()
