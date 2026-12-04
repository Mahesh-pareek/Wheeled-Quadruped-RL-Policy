import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from export import export


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--iterations", type=int, default=200)
    parser.add_argument("--envs", type=int, default=2048)
    args = parser.parse_args()
    root = Path("logs/him_rsl_rl/mjlab/stride_control")
    before = set(root.glob("*"))
    subprocess.run([sys.executable, "scripts/stride_control/train.py", "--task", "xTerra-StrideControl-Dhav1w-v1",
        "--warm_start", str(args.source), "--num_envs", str(args.envs), "--max_iterations", str(args.iterations),
        "--run_name", args.name, "--sim_dt", os.environ.get("STRIDE_SIM_DT", "0.005"), "--decimation", os.environ.get("STRIDE_DECIMATION", "4"), "--headless", "--logger", "tensorboard"], check=True)
    runs = [p for p in set(root.glob("*")) - before if p.is_dir() and p.name.endswith(args.name)]
    if len(runs) != 1:
        raise RuntimeError(f"Expected one new run; found {runs}")
    run = runs[0]
    output = Path("analysis/stride_control/training") / args.name
    if output.exists():
        raise FileExistsError(output)
    policies = []
    for checkpoint in sorted(run.glob("model_*.pt")):
        name = checkpoint.stem
        if name == "model_initial" or name.split("_")[-1].isdigit():
            policies.append(export(checkpoint, run / "params", output / "packages" / name, symmetry=0.5,
                tau_i=float(os.environ.get("STRIDE_HEADING_TAU", "4.0")),
                yaw_rate_blend=float(os.environ.get("STRIDE_YAW_RATE", "0.0"))))
    if not policies:
        raise RuntimeError("Training produced no exportable checkpoints")
    (output / "lineage.json").write_text(json.dumps({"run": str(run), "source": str(args.source),
        "requested_iterations": args.iterations, "num_envs": args.envs}, indent=2) + "\n")
    commands = ["5.5", "6.5", "7.0"]
    if float(os.environ.get("STRIDE_SPEED_CAP", "7.0")) > 7.0:
        commands += ["7.5", "8.0"]
    if float(os.environ.get("STRIDE_SPEED_CAP", "7.0")) >= 8.5:
        commands += ["8.5", "9.0", "9.5"]
    if os.environ.get("STRIDE_TRIAGE", "full") == "speed":
        subprocess.run([sys.executable, "scripts/stride_control/speed_campaign.py", "--policies", *map(str, policies),
            "--out", str(output / "triage"), "--workers", "6", "--commands", "8.5", "9.5"], check=True)
        return
    if os.environ.get("STRIDE_TRIAGE") == "recovery":
        sys.path.insert(0, str(Path("scripts").resolve()))
        import scorecard_dhav1w as sc
        jobs = [sc._job(f"recovery_{terrain}_{speed}", "dash", speed, 12., terrain=terrain,
                       stand=.5, ramp=1., steer=True, stop_at_x=35.)
                for terrain, speed in [("flat",5.5),("lane:0.08",3.5),("lane:0.12",3.5)]]
        jobs_path=output/"recovery_jobs.json"
        jobs_path.write_text(json.dumps(jobs,indent=2)+"\n")
        subprocess.run([sys.executable,"scripts/stride_control/speed_campaign.py","--policies",*map(str,policies),
                        "--jobs",str(jobs_path),"--out",str(output/"triage"),"--workers","6"],check=True)
        return
    subprocess.run([sys.executable, "scripts/stride_control/benchmark.py", "--policies", *map(str, policies),
        "--out", str(output / "triage"), "--workers", "6", "--commands", *commands,
        "--mode", "control" if os.environ.get("STRIDE_PROFILE") == "control" else "triage"], check=True)


if __name__ == "__main__":
    main()
