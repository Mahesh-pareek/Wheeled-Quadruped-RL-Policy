"""Fresh paired 5 ms team-derived dash checks; separate from search cases."""
import hashlib
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/stride_control")]
from team_dash import run_team

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'analysis/stride_control/v3/team_qualification')
    parser.add_argument('--policy-spec',type=Path)
    parser.add_argument('--seeds',type=int,nargs='+',default=[42103,42119])
    parser.add_argument('--commands',type=float,nargs='+',default=[8.,8.5])
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    policies = {"v3": ROOT / "lineage/stride_control_v3/submission/final.pt",
                "v2": ROOT / "lineage/stride_control_v3/frozen_v2/final.pt"}
    if args.policy_spec:
        policies={name:(ROOT/path).resolve() for name,path in json.loads(args.policy_spec.read_text()).items()}
    ceilings={name:yaml.safe_load(policy.with_name('deploy.yaml').read_text())['twist_command']['lin_vel_x'][1]
              for name,policy in policies.items()}
    jobs = [dict(name=f"fresh_team_cmd{v}_s{seed}", cmd_vx=v, seed=seed)
            for v in args.commands for seed in args.seeds]
    metadata = dict(jobs=jobs, policies={k: dict(path=str(p.relative_to(ROOT)), sha256=sha(p)) for k,p in policies.items()},
                    harness={str(p.relative_to(ROOT)):sha(p) for p in sorted((ROOT/"backtester").rglob("*.py"))},
                    note="Frozen v2 cmd8.5 is explicitly outside its declared max8 command envelope; cmd8 is the valid matched comparison. All cases use the current locally versioned team-derived harness, including its documented local modifications.")
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    rows = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        pending = {pool.submit(run_team, policy, job, out / name / job["name"]): name
                   for name,policy in policies.items() for job in jobs}
        for f in as_completed(pending):
            row = f.result()
            row["version"] = pending[f]
            row["within_command_envelope"] = row["cmd_vx"] <= ceilings[row['version']]
            rows.append(row)
            with (out / "runs.jsonl").open("a") as stream:
                stream.write(json.dumps(row) + "\n")
            print(json.dumps(row), flush=True)
    (out / "summary.json").write_text(json.dumps(dict(runs=rows), indent=2) + "\n")
