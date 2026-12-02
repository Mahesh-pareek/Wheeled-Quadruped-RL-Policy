#!/usr/bin/env python3
"""Markdown scoreboard from arena_comms/results/scores.jsonl (latest line per label+suite wins).

    python -I arena_board.py [--labels a,b,...] [--suites L0a,L1,...]

Columns per (label, suite): runs, falls, self-collision cases (by pair), unsafe runs, mission, mean progress,
mean vx, best 2 s speed, max tilt. A TOTAL row per label sums falls/self-collision over the shown suites
(the scoreboard rule's safety number) and averages progress.
"""
import argparse
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--labels"); ap.add_argument("--suites")
a = ap.parse_args()
rows = {}
for line in open(os.path.join(ROOT, os.environ.get("ARENA_SCORES", "results/scores.jsonl"))):
    r = json.loads(line)
    rows[(r["label"], r["suite"])] = r
labs = a.labels.split(",") if a.labels else sorted({k[0] for k in rows})
sel = lambda s: not a.suites or any(s.startswith(p) for p in a.suites.split(","))
ov = lambda r: (lambda o: f"{o['n']} ({o['fell']}/{o['unsafe']})" if o and o["n"] else "-")(r.get("over_envelope"))
vt = lambda r: "-" if not r.get("vx_track") else (lambda v: f"{v['target']}/{v['acceptable']}/{v['fail']} ({v['abs_mean']:.2f})")(r["vx_track"])
hz = lambda r: "-" if r.get("min_base_height_m") is None else f"{r['min_base_height_m']:.3f} ({r['low_height_runs']})"
f = lambda x, n=2: "-" if x is None else f"{x:.{n}f}"
print("| policy | suite | runs | falls | self-coll cases | unsafe | mission | progress | vx mean | best 2 s | max tilt | tilt ≥17° runs | min height (runs <0.3 m) | vx settled ≤0.5/≤0.8/fail (mean abs) | over-limit runs (fell/unsafe) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for l in labs:
    tot = {"n": 0, "fell": 0, "sc": 0, "unsafe": 0, "prog": [], "t17": 0, "low": 0}
    for (lab, s), r in sorted(rows.items()):
        if lab != l or not sel(s) or "error" in r:
            continue
        sc = r["self_collision_cases_by_pair"]
        nsc = r["failure_reasons"].get("self_collision", 0)
        pairs = ", ".join(f"{k} {v}" for k, v in sorted(sc.items(), key=lambda x: -x[1])) or "0"
        print(f"| {l} | {s} | {r['n']} | {r['fell']} | {nsc} ({pairs}) | {r['n'] - r['safe']} | {r['mission']} | "
              f"{f(r['progress'])} | {f(r['vx_mean'])} | {f(r['vx_peak_2s'])} | {f(r['max_tilt_deg'], 0)} | {r.get('tilt17_runs', '-')} | {hz(r)} | {vt(r)} | {ov(r)} |")
        tot["n"] += r["n"]; tot["fell"] += r["fell"]; tot["sc"] += nsc; tot["unsafe"] += r["n"] - r["safe"]; tot["t17"] += r.get("tilt17_runs") or 0; tot["low"] += r.get("low_height_runs") or 0
        if r["progress"] is not None:
            tot["prog"].append(r["progress"])
    if tot["n"]:
        p = sum(tot["prog"]) / len(tot["prog"]) if tot["prog"] else None
        print(f"| **{l}** | **TOTAL** | {tot['n']} | **{tot['fell']}** | **{tot['sc']}** | {tot['unsafe']} | | {f(p)} | | | | **{tot['t17']}** | **({tot['low']})** | | |")

# Falls / unsafe per commanded-speed bin, summed over the shown suites (pc-b's request; OBJECTIVES.md §1).
order = ["0-1", "1-3", "3-4", "4-5", "5-6", "6-7", "7-8", "8-max"]
print("\n| policy | " + " | ".join(f"{b} m/s" for b in order) + " |")
print("|---|" + "---|" * len(order))
for l in labs:
    agg = {b: [0, 0, 0] for b in order}
    for (lab, s), r in rows.items():
        if lab == l and sel(s) and "error" not in r:
            for b, v in r.get("by_cmd_bin", {}).items():
                if b in agg:
                    agg[b][0] += v["n"]; agg[b][1] += v["fell"]; agg[b][2] += v["unsafe"]
    print(f"| {l} | " + " | ".join(f"{a[1]}/{a[2]} of {a[0]}" if a[0] else "-" for a in agg.values()) + " |")
print("\ncells: falls/unsafe of runs, binned by the run's base cmd_vx")
