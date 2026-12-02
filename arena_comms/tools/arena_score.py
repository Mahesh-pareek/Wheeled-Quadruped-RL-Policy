#!/usr/bin/env python3
"""Summarise backtester suite outputs into one JSON line per (label, suite) for the arena scoreboard.

    python -I arena_score.py <label> [--vmax V] <suite_out_dir> [<suite_out_dir> ...] >> arena_comms/work/scores.jsonl

Fields (per suite): n, fell, safe, mission, self_collisions by pair type (spike_thigh, wheel_hip,
hip_calf, wheel_wheel, wheel_calf, other), tilt falls, mean/peak speed, mean 100 m time, progress, worst
torque-saturation fraction, tracking (vx_err_rms, yaw_rmse) -- tracking is reported, not ranked.
With --vmax (the policy's deploy lin_vel_x max), runs whose cmd_vx exceeds it are excluded from every
field and only counted under over_envelope.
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


def vx_fields(d, keep):
    """User rule: settled vx error within +-0.5 m/s (target), +-0.8 (acceptable), else fail (from min_height.py)."""
    g = []
    for f in glob.glob(os.path.join(d, "cases/*/analysis/vx_tracking.json")):
        if f.split(os.sep)[-3] in keep:
            v = json.load(open(f))
            if v.get("vx_settled_n"):
                g.append(v)
    if not g:
        return {"vx_track": None}
    c = Counter(v["vx_grade"] for v in g)
    return {"vx_track": {"n": len(g), "target": c["target"], "acceptable": c["acceptable"], "fail": c["fail"],
                         "abs_mean": round(sum(v["vx_settled_abs_mean"] for v in g) / len(g), 3),
                         "worst_abs": max(v["vx_settled_abs_mean"] for v in g)}}


def height_fields(d, keep, limit=0.3):
    """User rule: base height above the ground below it stays > 0.3 m (from min_height.py; reported, not ranked)."""
    h = []
    for f in glob.glob(os.path.join(d, "cases/*/analysis/min_base_height.json")):
        if f.split(os.sep)[-3] in keep:
            v = json.load(open(f)).get("min_base_height_m")
            if v is not None:
                h.append(v)
    if not h:
        return {"min_base_height_m": None, "low_height_runs": None, "height_runs": 0}
    return {"min_base_height_m": round(min(h), 3), "low_height_runs": sum(x < limit for x in h), "height_runs": len(h)}


BINS = [(-99, 1), (1, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 99)]   # pc-b's commanded-speed bins


def peak_cmd(r):
    """Largest |cmd vx| the run was given (cmd_vx column, plus command timeline peaks when recorded)."""
    v = [abs(float(r[k])) for k in ("cmd_vx", "cmd_vx_max") if r.get(k) not in (None, "")]
    return max(v) if v else 0.0


def by_bin(rows):
    out = {}
    for lo, hi in BINS:
        sel = [r for r in rows if lo <= peak_cmd(r) < hi]
        if sel:
            out[f"{max(lo, 0)}-{hi if hi < 99 else 'max'}"] = {
                "n": len(sel), "fell": sum(r["fell"] == "True" for r in sel),
                "unsafe": sum(r["safety_pass"] != "True" for r in sel)}
    return out


def score(label, d, vmax=None):
    allrows = [r for r in csv.DictReader(open(os.path.join(d, "summary.csv"))) if r["status"] == "completed"]
    # runs commanded above the policy's own deploy limit are reported apart, never counted (critic r1)
    over = lambda r: vmax is not None and r.get("cmd_vx") not in (None, "") and float(r["cmd_vx"]) > vmax + 1e-6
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
        "fell": sum(r["fell"] == "True" for r in rows),
        "safe": sum(r["safety_pass"] == "True" for r in rows),
        "mission": sum(r["mission_success"] == "True" for r in rows),
        "failure_reasons": dict(reasons), "self_collision_cases_by_pair": dict(pairs),
        "vx_mean": mean(fl("achieved_vx_mean")), "vx_peak_2s": max(fl("max_sustained_forward_2s_mps"), default=None),
        "t100_mean": mean(fl("finish_100m_s")), "progress": mean(fl("progress_fraction")),
        "max_tilt_deg": max(fl("max_tilt_deg"), default=None),
        # user rule relayed by pc-b (pitch/roll < 17 deg): runs that reached >= 17 deg; reported, not ranked
        "tilt17_runs": sum(max(float(r.get("max_roll_abs_deg") or 0), float(r.get("max_pitch_abs_deg") or 0)) >= 17.0
                           for r in rows),
        **height_fields(d, keep),
        **vx_fields(d, keep),
        "sat_worst_joint_mean": mean(fl("saturated_frac_worst_joint")),
        "vmax": vmax, "over_envelope": {"n": len(out), "fell": sum(r["fell"] == "True" for r in out),
                                         "unsafe": sum(r["safety_pass"] != "True" for r in out)},
        "by_cmd_bin": by_bin(rows),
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
