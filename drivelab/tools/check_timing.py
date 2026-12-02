#!/usr/bin/env python3
"""Check DriveLab telemetry for the timing mismatch between joint speed and motor torque.

For each session's telemetry.csv, every (speed, applied torque) pair is tested against the motor
envelope, the region the motor can deliver (the law named in joint_summary.json; sessions without one
used the simulator law). The pair is tested twice:
  dq_*          the joint speed in the "dq" column
  dq_at_clip_*  the speed the torque was actually clipped at (logged since the 16 Nov updates)
The applied torque is clipped at dq_at_clip, so that pairing is always inside, with 0 violations. If
dq_* is from another moment, as in sessions before update 5 where it came from the START of the 20 ms
step, the dq_* pairing falls outside the envelope and |dq - dq_at_clip| is large.

    python ~/detours/drivelab/tools/check_timing.py                 # newest 6 sessions
    python ~/detours/drivelab/tools/check_timing.py <session dir> ...
"""
import csv
import glob
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from motor import bench_limits  # noqa: E402

SAT = {"hip": (40.0, 19.0315), "thigh": (40.0, 19.0315), "calf": (80.0, 9.5157), "wheel": (14.0, 45.0)}
TOL = 0.5   # N·m, for the 2-decimal rounding in the CSV


def edge_excess(w, tau, kind, law="sim"):
    """How far [N·m] the torque lies outside the envelope at speed w (0 if inside)."""
    if law == "bench" and kind != "wheel":
        lo, hi = bench_limits(w, 2.0 if kind == "calf" else 1.0)
        return max(0.0, tau - float(hi), float(lo) - tau)
    sat, vnl = SAT[kind]
    v = max(-2 * vnl, min(2 * vnl, w))
    hi, lo = min(sat * (1 - v / vnl), sat), max(sat * (-1 - v / vnl), -sat)
    return max(0.0, tau - hi, lo - tau)


def pct(a, q):
    if not a:
        return float("nan")
    a = sorted(a)
    return a[min(len(a) - 1, int(q * (len(a) - 1) + 0.5))]


def check(path):
    rows = list(csv.DictReader(open(path)))
    if not rows:
        return print(f"{path}: empty")
    joints = [k[3:] for k in rows[0] if k.startswith("dq_") and not k.startswith("dq_at_clip_")]
    has_clip = f"dq_at_clip_{joints[0]}" in rows[0]
    summary = os.path.join(os.path.dirname(path), "joint_summary.json")
    law = (json.load(open(summary)).get("motor") if os.path.isfile(summary) else None) or "sim"
    # moving = the robot is driving (body speed > 0.3 m/s); idle standing would hide any timing offset
    moving = [r for r in rows if abs(float(r.get("vx_b") or 0)) > 0.3 or abs(float(r.get("vy_b") or 0)) > 0.3]
    name = os.path.basename(os.path.dirname(path))
    print(f"\n{name}  ({len(rows)} steps, {len(moving)} while driving, motor law: {law})")
    if not has_clip:
        return print("  (no dq_at_clip_* columns: recorded before the 16 Nov updates)")
    if not moving:
        return print("  (robot never drove faster than 0.3 m/s: nothing to compare)")
    calves = [j for j in joints if "calf" in j]
    d = [abs(float(r[f"dq_{j}"]) - float(r[f"dq_at_clip_{j}"])) for r in moving for j in calves]
    ex_dq = [edge_excess(float(r[f"dq_{j}"]), float(r[f"tau_{j}"]), j.split("_")[1], law) for r in moving for j in joints]
    ex_cl = [edge_excess(float(r[f"dq_at_clip_{j}"]), float(r[f"tau_{j}"]), j.split("_")[1], law)
             for r in moving for j in joints]
    n_out_dq = sum(x > TOL for x in ex_dq)
    n_out_cl = sum(x > TOL for x in ex_cl)
    p50, p95, mx = pct(d, .5), pct(d, .95), max(d)
    print(f"  calves |dq - dq_at_clip| while driving: median {p50:.3f}  p95 {p95:.3f}  max {mx:.2f} rad/s")
    print(f"  points outside envelope, speed = dq_*         : {n_out_dq:6d} ({100 * n_out_dq / len(ex_dq):.2f} %)"
          f"  worst {max(ex_dq):6.1f} N·m beyond the edge")
    print(f"  points outside envelope, speed = dq_at_clip_* : {n_out_cl:6d} ({100 * n_out_cl / len(ex_cl):.2f} %)"
          f"  worst {max(ex_cl):6.1f} N·m")
    verdict = ("dq_* is from a DIFFERENT moment than the torque (start of the 20 ms step: recorded before update 5)"
               if p50 > 0.3 else "dq_* and the torque are from the same moment (within 0.5 ms: update 5 or later)")
    print(f"  -> {verdict}")


paths = sys.argv[1:] or sorted(glob.glob(os.path.expanduser("~/detours/drivelab/logs/*/telemetry.csv")),
                               key=os.path.getmtime)[-6:]
for p in paths:
    p = os.path.expanduser(p)
    check(os.path.join(p, "telemetry.csv") if os.path.isdir(p) else p)
