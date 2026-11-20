#!/usr/bin/env python3
"""Summarise backtester suite outputs into one JSON line per (label, suite) for the arena scoreboard.

    python -I arena_score.py <label> [--vmax V] <suite_out_dir> [<suite_out_dir> ...] >> arena/scores.jsonl

Fields (per suite): n, fell, safe, mission, self_collisions by pair type (spike_thigh, wheel_hip,
hip_calf, wheel_wheel, wheel_calf, other), tilt falls, mean/peak speed, mean 100 m time, progress, worst
torque-saturation fraction, tracking (vx_err_rms, yaw_rmse) -- tracking is reported, not ranked.
With --vmax (the policy's deploy lin_vel_x max), runs whose largest forward command (the initial cmd_vx and every
command_timeline entry) exceeds it are excluded from every field and only counted under over_envelope.
Runs that did not complete (summary status other than "completed") are never scored silently: they are listed
under "incomplete" with their status, and "complete" is false for that suite.
"""
import csv
import glob
import json
import os
import re
import sys
from collections import Counter


def pair_kind(a, b):
    ab = a + b
    if "trunk_" in ab and "thigh" in ab:
        return "spike_thigh" if ("front" in ab or "rear" in ab) else "trunk_thigh"
    if "trunk_" in ab:
        return "trunk_lower"
    if "hip" in ab and "wheel" in ab:
        return "wheel_hip"
    if "hip" in ab and "calf" in ab:
        return "hip_calf"
    if a.endswith("wheel_collision") and b.endswith("wheel_collision"):
        return "wheel_wheel"
    if "wheel" in ab and "calf" in ab:
        return "wheel_calf"
    return "other"


def mean(x):
    return round(sum(x) / len(x), 3) if x else None


def max_cmd_vx(d, r):
    """Largest forward command of a run: the initial cmd_vx and every command_timeline entry."""
    vals = [float(r["cmd_vx"])] if r.get("cmd_vx") not in (None, "") else []
    f = os.path.join(d, "cases", r["case_id"], "scenario.json")
    if os.path.exists(f):
        sc = json.load(open(f)).get("scenario", {})
        vals += [float(sc["cmd_vel"][0])] if sc.get("cmd_vel") else []
        vals += [float(t["cmd_vel"][0]) for t in sc.get("command_timeline", []) if t.get("cmd_vel")]
    return max(vals) if vals else None


def score(label, d, vmax=None):
    every = list(csv.DictReader(open(os.path.join(d, "summary.csv"))))
    allrows = [r for r in every if r["status"] == "completed"]
    incomplete = [{"case_id": r["case_id"], "status": r["status"]} for r in every if r["status"] != "completed"]
    # runs commanded above the policy's own deploy limit (at any time) are reported apart, never counted
    over = lambda r: vmax is not None and (max_cmd_vx(d, r) or 0.0) > vmax + 1e-6
    rows = [r for r in allrows if not over(r)]
    out = [r for r in allrows if over(r)]
    fl = lambda k: [float(r[k]) for r in rows if r.get(k) not in (None, "")]
    reasons = Counter()
    for r in rows:
        for x in r["failure_reasons"].strip("[]").replace("'", "").split(","):
            if x.strip():
                reasons[x.strip()] += 1
    keep = {r["case_id"] for r in rows}
    pairs = Counter()
    for f in glob.glob(os.path.join(d, "cases/*/analysis/mission_events.jsonl")):
        if f.split(os.sep)[-3] not in keep:
            continue
        seen = set()
        for line in open(f):
            m = re.search(r'"geom_pair": \["([^"]+)", "([^"]+)"\]', line)
            if m:
                seen.add(pair_kind(*m.groups()))
        pairs.update(seen)                      # count cases, not contact steps
    return {
        "label": label, "suite": os.path.basename(os.path.normpath(d)), "n": len(rows),
        "complete": not incomplete, "incomplete": incomplete,
        "fell": sum(r["fell"] == "True" for r in rows),
        "safe": sum(r["safety_pass"] == "True" for r in rows),
        "mission": sum(r["mission_success"] == "True" for r in rows),
        "failure_reasons": dict(reasons), "self_collision_cases_by_pair": dict(pairs),
        "vx_mean": mean(fl("achieved_vx_mean")), "vx_peak_2s": max(fl("max_sustained_forward_2s_mps"), default=None),
        "t100_mean": mean(fl("finish_100m_s")), "progress": mean(fl("progress_fraction")),
        "max_tilt_deg": max(fl("max_tilt_deg"), default=None),
        "sat_worst_joint_mean": mean(fl("saturated_frac_worst_joint")),
        "vmax": vmax, "over_envelope": {"n": len(out), "fell": sum(r["fell"] == "True" for r in out),
                                         "unsafe": sum(r["safety_pass"] != "True" for r in out)},
        "tracking": {"vx_err_rms": mean(fl("vx_err_rms")), "yaw_rmse": mean(fl("yaw_rmse_radps"))},
    }


if __name__ == "__main__":
    args = sys.argv[1:]
    vmax = None
    if "--vmax" in args:
        i = args.index("--vmax"); vmax = float(args[i + 1]); del args[i:i + 2]
    if len(args) < 2:
        sys.exit(__doc__)
    for d in args[1:]:
        if os.path.exists(os.path.join(d, "summary.csv")):
            print(json.dumps(score(args[0], d, vmax)))
        else:
            print(json.dumps({"label": sys.argv[1], "suite": os.path.basename(os.path.normpath(d)), "error": "no summary.csv"}))
