"""Re-run G2's unsafe cases with a video each, then check the re-run gives G2's verdict again.

    P=<pull_requests> BT=<PR #32 back-tester> PY=<venv>/bin/python python3 render_unsafe.py [run filter ...] [--list]

A filter keeps runs whose name contains it (e.g. pr35__hard, pr36__real_M1_s7). --list only prints the cases.
Case seeds are sha256(base_seed:scenario_id:trial), so a suite cut down to the unsafe cases replays them with
G2's seeds. Videos land in renders/<run>/cases/<case>/media/rollout.mp4. On macOS, run from a desktop Terminal.
"""
import csv, json, os, re, subprocess, sys
from pathlib import Path

T = Path(__file__).resolve().parent
G2, R = T.parent / "results" / "g2", T.parent / "renders"
filters = [a for a in sys.argv[1:] if a != "--list"]
suite = json.load(open(T / "real.json"))
same_keys = ("safety_pass", "fell_at_s", "failure_reasons", "max_tilt_deg")
for s in sorted(G2.glob("*/summary.csv")):
    run = s.parent.name
    if filters and not any(f in run for f in filters):
        continue
    bad = {r["scenario_id"]: r for r in csv.DictReader(open(s)) if r["safety_pass"] != "True"}
    if not bad:
        continue
    print(f"{run}: {len(bad)} unsafe: {', '.join(bad)}", flush=True)
    if "--list" in sys.argv:
        continue
    tag, preset, seed = re.fullmatch(r"(.+)__(real|hard)_M1_s(\d+)", run).groups()
    R.mkdir(exist_ok=True)
    cut = R / f"{run}.suite.json"
    json.dump({**suite, "scenarios": [x for x in suite["scenarios"] if x["id"] in bad]}, open(cut, "w"), indent=1)
    subprocess.run([str(T / "g2.sh"), preset, seed, tag], check=True,
                   env={**os.environ, "SUITE": str(cut), "OUT": str(R), "XFLAGS": "--video"})
    for r in csv.DictReader(open(R / run / "summary.csv")):
        g = bad[r["scenario_id"]]
        diff = [k for k in same_keys if r[k] != g[k]]
        print(f"  {r['scenario_id']:42} {'reproduced' if not diff else 'DIFFERS from G2 in ' + ', '.join(diff)}"
              f"  {r['case_id']}/media/rollout.mp4")
