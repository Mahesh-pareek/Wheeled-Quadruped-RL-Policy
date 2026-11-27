"""Run the whole arena on one policy, in parallel, and score it.

    python -I arena/scripts/run_arena.py --label mypolicy --policy-dir submission -j 16
    python -I arena/scripts/run_arena.py --label hw_mypolicy --policy-dir submission -j 16 --leg-curve bench

Run from the repo root. --policy-dir holds policy.pt and deploy.yaml. For every stress level (seeds 42 and 43) and
the two nominal dashes (seed 42), each suite is split into one-scenario parts that run as separate backtester
processes (-j at a time, one thread each), then merged into results/<label>/<suite>[_s<seed>]/summary.csv + cases/,
exactly as a single backtester run would lay it out (case ids get a p<part>_ prefix so they stay unique). A part
that already has a summary.csv is skipped, so an interrupted run resumes. Raw per-step CSVs are deleted after each
stress part (they are ~10 MB per run); the dash suites keep theirs. Each merged suite is scored with arena_score.py
and appended to arena/scores.jsonl; compare labels with arena_compare.py.

--leg-curve bench gives hardware-strength leg motors (the bench-measured curve, evaluation only); by convention such
labels start with hw_. --physics defaults to "team" (5 ms, impratio 10), the preset every arena number so far was
measured with; pass --physics organisers for the organisers' solver, and compare only results of the same preset.
"""
import argparse
import csv
import glob
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

LEVELS = ["L0a_holdout", "L0b_hard", "L1", "L2", "L3", "L4mid", "L5mid", "L6",
          "L1v", "L2v", "L3v", "L4midv", "L5midv", "L6v"]
DASHES = ["spd_flat", "spd_top"]
RAW = ("timeseries_sim.csv", "policy.csv", "timeseries_policy.csv", "action_judgements.csv")

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--label", required=True)
p.add_argument("--policy-dir", required=True)
p.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 4)
p.add_argument("--levels", nargs="+", default=LEVELS)
p.add_argument("--seeds", nargs="+", type=int, default=[42, 43])
p.add_argument("--no-dashes", action="store_true")
p.add_argument("--leg-curve", choices=("dc", "bench"), default="dc")
p.add_argument("--physics", default="team")
p.add_argument("--vmax", type=float, default=None,
               help="the policy's deploy lin_vel_x max; runs commanded above it are excluded from the score")
p.add_argument("--results", default="results")
a = p.parse_args()

pol = os.path.join(a.policy_dir, "policy.pt")
cfg = os.path.join(a.policy_dir, "deploy.yaml")
for f in (pol, cfg):
    if not os.path.exists(f):
        sys.exit(f"missing {f}")

suites = [(lev, "stress", s) for lev in a.levels for s in a.seeds]
if not a.no_dashes:
    suites += [(d, "nominal", 42) for d in DASHES]

tasks = []
for lev, mode, seed in suites:
    d = json.load(open(f"arena/levels/{lev}.suite.json"))
    out = os.path.join(a.results, a.label, f"{lev}.suite" + ("" if seed == 42 else f"_s{seed}"))
    os.makedirs(os.path.join(out, "parts"), exist_ok=True)
    for i, s in enumerate(d["scenarios"]):
        part = os.path.join(out, "parts", f"{i:02d}_{s['id']}")
        with open(part + ".json", "w") as f:
            json.dump(dict(d, scenarios=[s]), f)
        tasks.append((lev, mode, seed, part))

env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
env.pop("XT_ACT_CURVE", None)


def run(t):
    lev, mode, seed, part = t
    if os.path.exists(os.path.join(part, "summary.csv")):
        return True
    cmd = [sys.executable, "-m", "backtester", "--policy", pol, "--deploy-cfg", cfg, "--suite", part + ".json",
           "--mode", mode, "--seed", str(seed), "--out", part, "--physics", a.physics, "--leg-curve", a.leg_curve]
    with open(part + ".log", "w") as log:
        ok = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env).returncode == 0
    if mode == "stress":
        for f in glob.glob(os.path.join(part, "**", "*.csv"), recursive=True):
            if os.path.basename(f) in RAW:
                os.remove(f)
    if not ok:
        print(f"[arena] FAILED {part} (see {part}.log)", flush=True)
    return ok


print(f"[arena] {a.label}: {len(tasks)} parts over {len(suites)} suites, {a.jobs} at a time", flush=True)
with ThreadPoolExecutor(a.jobs) as ex:
    done = 0
    for _ in ex.map(run, tasks):
        done += 1
        if done % 50 == 0:
            print(f"[arena] {done}/{len(tasks)}", flush=True)

os.makedirs("arena", exist_ok=True)
for lev, mode, seed in suites:
    out = os.path.join(a.results, a.label, f"{lev}.suite" + ("" if seed == 42 else f"_s{seed}"))
    parts = sorted(glob.glob(os.path.join(out, "parts", "*", "summary.csv")))
    rows, header = [], None
    shutil.rmtree(os.path.join(out, "cases"), ignore_errors=True)
    os.makedirs(os.path.join(out, "cases"))
    for pth in parts:
        r = list(csv.DictReader(open(pth)))
        if not r:
            continue
        header = header or list(r[0].keys())
        pre = os.path.basename(os.path.dirname(pth)).split("_")[0]
        for x in r:
            old = x["case_id"]
            x["case_id"] = f"p{pre}_{old}"
            src = os.path.join(os.path.dirname(pth), "cases", old)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(out, "cases", x["case_id"]))
            rows.append(x)
    n_exp = len(json.load(open(f"arena/levels/{lev}.suite.json"))["scenarios"])
    if header:
        with open(os.path.join(out, "summary.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=header)
            w.writeheader()
            w.writerows(rows)
    status = "DONE" if len(parts) == n_exp else f"INCOMPLETE {len(parts)}/{n_exp} parts"
    print(f"[arena] {a.label} {os.path.basename(out)}: {len(rows)} runs from {len(parts)}/{n_exp} parts -> {status}")
    if header:
        cmd = [sys.executable, "-I", "arena/scripts/arena_score.py", a.label, out]
        if a.vmax is not None:
            cmd[4:4] = ["--vmax", str(a.vmax)]
        line = subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
        if line:
            with open("arena/scores.jsonl", "a") as f:
                f.write(line + "\n")
