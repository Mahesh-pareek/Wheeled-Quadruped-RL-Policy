"""Compare labels over the arena: totals on the stress suites every label has, the dashes, and the stairs rows.

    python -I arena/scripts/arena_compare.py <ref label> <label> [...] [--scores arena/scores.jsonl] [--results results]

Reads the lines run_arena.py (or arena_score.py) appended to the scores file; the latest line per (label, suite)
wins. falls / selfc / unsafe are summed over the shared stress suites (both seeds), prog and sat are means over
them. Compare normal-motor labels with each other and hw_ (bench-curve) labels with each other, never across, and
only results of the same --physics preset.
"""
import argparse
import csv
import json
import os

p = argparse.ArgumentParser()
p.add_argument("labels", nargs="+")
p.add_argument("--scores", default="arena/scores.jsonl")
p.add_argument("--results", default="results")
a = p.parse_args()
labs = a.labels
R = {}
for line in open(a.scores):
    d = json.loads(line)
    if d.get("label") in labs and "error" not in d:
        R[(d["label"], d["suite"])] = d
su = sorted({s for (_, s) in R if not s.startswith("spd") and all((x, s) in R for x in labs)})
print(f"shared stress suites: {len(su)}")
print(f"{'label':16s} {'falls':>6s} {'selfc':>6s} {'unsafe':>7s} {'runs':>6s} {'prog':>6s} {'sat':>6s}")
for lab in labs:
    f = sc = un = n = 0
    prog = st = 0.0
    for s in su:
        d = R[(lab, s)]
        f += d["fell"]
        sc += d["failure_reasons"].get("self_collision", 0)
        un += d["n"] - d["safe"]
        n += d["n"]
        prog += d["progress"]
        st += d.get("sat_worst_joint_mean") or 0
    k = max(1, len(su))
    print(f"{lab:16s} {f:6d} {sc:6d} {un:7d} {n:6d} {prog / k:6.3f} {st / k:6.3f}")
for s in ("spd_flat.suite", "spd_top.suite"):
    row = [f"{lab}: mean {R[(lab, s)]['vx_mean']:.2f} best2s {R[(lab, s)]['vx_peak_2s'] or 0:.2f}"
           for lab in labs if (lab, s) in R]
    if row:
        print(s, "  ".join(row))
STAIRS = [("L0a_holdout", "holdout_10cm_steps_at_speed"), ("L0a_holdout", "holdout_step"),
          ("L1", "stairs_3ms_heavy"), ("L1", "stairs_2ms_slick_heavy"), ("L2", "seam_band06_stairs")]
print("stairs scenarios (both seeds): falls / unsafe / runs, progress")
for lev, sid in STAIRS:
    row = []
    for lab in labs:
        rs = []
        for z in ("", "_s43"):
            fn = os.path.join(a.results, lab, f"{lev}.suite{z}", "summary.csv")
            if os.path.exists(fn):
                rs += [r for r in csv.DictReader(open(fn)) if r["scenario_id"] == sid]
        if rs:
            prog = sum(float(r["progress_fraction"] or 0) for r in rs) / len(rs)
            row.append(f"{lab}: {sum(r['fell'] == 'True' for r in rs)}/"
                       f"{sum(r['safety_pass'] != 'True' for r in rs)}/{len(rs)} {prog:.2f}")
    if row:
        print(f"  {sid:30s} " + " | ".join(row))
