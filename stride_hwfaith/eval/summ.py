"""hwfaith read-out: one row per back-test run (<tag>__<suite>), the 22 Nov review's measures.

    python summ.py <runs_dir> [substring ...]

safe      cases with safety_pass / cases
vx        mean achieved forward speed over the cases (the PR #22 score: unsafe cases count 0)
top2s     best 2 s forward speed of the fastest case (leaderboard's max vx)
sat       mean over cases of the mean leg-joint saturated fraction (requested torque clipped by the motor curve)
satW      worst single leg joint's saturated fraction over all cases
calf      worst calf |dq| / no-load speed
corn      worst leg |dq| / measured-curve corner speed (9.9 rad/s hip/thigh, 4.95 knee); organisers: stay <= 1.1
lim       worst joint-limit overrun (rad); hardware derates joints that hit their stops
hip       mean |hip - default| (rad): "keep hips at zero"
zhf       mean high-frequency body-z RMS (m/s): "z com changing very high"
Fpk       worst wheel peak normal force (N): limit 4000
cot       mean cost of transport (abs)
tilt      worst tilt (deg)
yaw/vy    mean yaw-rate / vy tracking RMSE on cases that command them
"""
import glob
import json
import os
import sys


def mean(v):
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else float("nan")


def row(run):
    cases = sorted(glob.glob(f"{run}/cases/*/case_summary.json"))
    if not cases:
        return None
    S = [json.load(open(c)) for c in cases]
    legs = lambda m: {k: v for k, v in m["per_joint"].items() if "wheel" not in k}
    sat, satw, calf, corn, hip, zhf, fpk = [], 0.0, 0.0, 0.0, [], [], 0.0
    for s in S:
        m = s.get("metrics") or {}
        if "per_joint" in m:
            pj = legs(m)
            sat.append(mean([v.get("saturated_frac") for v in pj.values()]))
            satw = max(satw, max(v.get("saturated_frac") or 0 for v in pj.values()))
            calf = max(calf, max(v.get("dq_peak_frac_of_no_load") or 0 for k, v in pj.items() if "calf" in k))
            corn = max(corn, max((v.get("dq_peak") or 0) / (4.95 if "calf" in k else 9.9) for k, v in pj.items()))
            hip.append(mean([v.get("q_dev_from_default_mean") for k, v in pj.items() if "hip" in k]))
        if "base_motion" in m:
            zhf.append(m["base_motion"]["lin"]["z"].get("high_rms"))
        for v in (m.get("contact") or {}).values():
            if isinstance(v, dict) and v.get("peak_normal_N"):
                fpk = max(fpk, v["peak_normal_N"])
    safe = [bool(s.get("safety_pass")) for s in S]
    vx = [(s.get("achieved_vx_mean") or 0) if ok else 0.0 for s, ok in zip(S, safe)]
    top = max((s.get("max_sustained_forward_2s_mps") or 0) for s in S)
    yaw = [s.get("yaw_rmse_radps") for s in S if "yaw" in s["scenario_id"]]
    vy = [s.get("vy_rmse_mps") for s in S if "vy" in s["scenario_id"]]
    fails = sorted({r for s in S for r in (s.get("failure_reasons") or [])})
    return dict(run=os.path.basename(run), safe=f"{sum(safe)}/{len(S)}", vx=mean(vx), top2s=top, sat=mean(sat), satW=satw,
                calf=calf, corn=corn, lim=max((s.get("joint_limit_violation_max_rad") or 0) for s in S), hip=mean(hip), zhf=mean(zhf), Fpk=fpk, cot=mean([s.get("cot_abs") for s in S]),
                tilt=max((s.get("max_tilt_deg") or 0) for s in S), yaw=mean(yaw), vy=mean(vy), fails=",".join(fails)[:40])


if __name__ == "__main__":
    runs = sorted(d for d in glob.glob(f"{sys.argv[1]}/*__*") if os.path.isdir(d))
    keys = sys.argv[2:]
    rows = [r for d in runs if (not keys or any(k in d for k in keys)) and (r := row(d))]
    cols = ["run", "safe", "vx", "top2s", "sat", "satW", "calf", "corn", "lim", "hip", "zhf", "Fpk", "cot", "tilt", "yaw", "vy", "fails"]
    fmt = lambda v: f"{v:.3f}" if isinstance(v, float) else str(v)
    w = {c: max(len(c), *(len(fmt(r[c])) for r in rows)) for c in cols} if rows else {}
    print("  ".join(c.ljust(w[c]) for c in cols))
    for r in rows:
        print("  ".join(fmt(r[c]).ljust(w[c]) for c in cols))
