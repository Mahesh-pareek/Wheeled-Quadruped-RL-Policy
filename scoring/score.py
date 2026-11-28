"""Scorecard: hard gates (any failure = FAIL) and 0-100 category scores per run, then per policy.

Each measure maps linearly from its 'bad' value (score 0) to its 'good' value (score 100), clipped. Weights and
ranges live in scoring/weights.json so the team can tune them without touching code.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CFG = HERE / "weights.json"


def _lin(v, bad, good):
    if v is None:
        return None
    if good == bad:
        return 100.0
    return max(0.0, min(100.0, 100.0 * (v - bad) / (good - bad)))


def legs(mon, kind=None):
    return {k: v for k, v in mon["joints"].items() if v["kind"] != "wheel" and (kind is None or v["kind"] == kind)}


def measures(metrics, meta):
    """Flat dict of the numbers scored and shown in tables."""
    dl, mon, sc = metrics["drivelab"], metrics["monitor"], metrics["scenario"]
    L = legs(mon)
    knees = legs(mon, "calf")
    wheels = {k: v for k, v in mon["joints"].items() if v["kind"] == "wheel"}
    drift = dl.get("drift", {})
    dist = drift.get("distance_along_spawn_heading_m") or dl.get("finish_x_m") or 0.0
    m = {
        "end": metrics["end_reason"], "fell": metrics["end_reason"] == "fall",
        "t100_s": dl.get("time_to_finish_s"), "v_max": dl.get("v_max_mps"), "v_avg": dl.get("v_avg_mps"),
        "drift_m": abs(drift.get("lateral_at_end_m") or 0.0),
        "drift_per_100m": abs(drift.get("lateral_at_end_m") or 0.0) * 100.0 / max(abs(dist), 20.0),
        "heading_change_deg": abs(drift.get("heading_change_deg") or 0.0),
        "tilt_max_deg": dl.get("stability", {}).get("max_tilt_deg"),
        "pitch_max_deg": dl.get("stability", {}).get("max_abs_pitch_deg"),
        "roll_max_deg": dl.get("stability", {}).get("max_abs_roll_deg"),
        "launch_pitch_deg": sc.get("launch_pitch_deg"),
        "self_contact_ms": mon["self_collision"]["contact_time_ms"],
        "self_events": len(mon["self_collision"]["events"]),
        "min_clearance_mm": mon["self_collision"].get("min_clearance_mm"),
        "one_wheel_pct": mon["support"]["one_wheel_pct"],
        "hard_stop_margin_rad": min(v["margin_hard_rad"] for v in L.values()),
        "stop_hits": sum(v["stop_hits"] for v in L.values()),
        "stop_hit_speed": max(v["stop_hit_speed"] for v in L.values()),
        "outside_soft_pct": max(v["outside_soft_pct"] for v in L.values()),
        "hip_abd_max_rad": max(max(abs(v["q_min"]), abs(v["q_max"])) for k, v in L.items() if v["kind"] == "hip"),
        "knee_speed_frac_zero": max(v["speed_peak_frac_zero"] for v in knees.values()),
        "knee_over_corner_pct": max(v["over_corner_pct"] for v in knees.values()),
        "leg_over_zero_pct": max(v["over_zero_pct"] for v in L.values()),
        "thigh_tau_peak_frac": max(v["tau_peak_frac"] for v in L.values() if v["kind"] == "thigh"),
        "knee_tau_peak_frac": max(v["tau_peak_frac"] for v in knees.values()),
        "leg_tau_rms_frac": max(v["tau_rms_frac"] for v in L.values()),
        "leg_rms10s_peak_frac": max(v["tau_rms10s_peak"] / (80.0 if v["kind"] == "calf" else 40.0) for v in L.values()),
        "leg_at_limit_pct": max(v["at_limit_pct"] for v in L.values()),
        "over_measured_pct": max(v["over_measured_pct"] for v in L.values()),
        "peak_over_measured": max(v["peak_over_measured"] for v in L.values()),
        "leg_braking_pct": max(v["braking_pct"] for v in L.values()),
        "sign_flips_per_s": max(v["sign_flips_per_s"] for v in L.values()),
        "wheel_over_rated_pct": max(v["over_corner_pct"] for v in wheels.values()),
        "wheel_speed_peak": max(v["speed_peak"] for v in wheels.values()),
        "peak_power_W": mon["power"]["peak_motoring_W"], "peak_brake_power_W": mon["power"]["peak_braking_W"],
        "energy_J": mon["power"]["energy_motor_J"],
        "energy_per_100m_J": mon["power"]["energy_motor_J"] * 100.0 / max(abs(dist), 5.0),
    }
    for key in ("stop_time_s", "stop_distance_m", "brake_pitch_max_deg", "yaw_rate_track_err", "turn_roll_max_deg",
                "stand_drift_m", "stand_joint_speed_rms", "lateral_track_rmse", "lateral_speed_ratio",
                "lateral_fwd_leak", "lateral_yaw_drift_deg", "yaw_track_rmse", "spin_rate_ratio", "spin_pos_drift_m"):
        if key in sc:
            m[key] = sc[key]
    return m


def score_run(metrics, meta, cfg=None):
    cfg = cfg or json.loads(DEFAULT_CFG.read_text())
    m = measures(metrics, meta)
    kind = meta["scenario"]["kind"]
    gates = []
    for g in cfg["gates"]:
        if g.get("kinds") and kind not in g["kinds"]:
            continue
        v = m.get(g["measure"])
        if v is None:
            continue
        ok = (v <= g["max"]) if "max" in g else (v >= g["min"]) if "min" in g else (not v)
        gates.append({"name": g["name"], "measure": g["measure"], "value": v, "ok": bool(ok), "why": g["why"]})
    cats = {}
    for cname, items in cfg["categories"].items():
        parts = []
        for it in items:
            if it.get("kinds") and kind not in it["kinds"]:
                continue
            s = _lin(m.get(it["measure"]), it["bad"], it["good"])
            if s is not None:
                parts.append({"measure": it["measure"], "value": m.get(it["measure"]), "score": round(s, 1),
                              "weight": it.get("weight", 1.0), "bad": it["bad"], "good": it["good"]})
        if parts:
            w = sum(p["weight"] for p in parts)
            cats[cname] = {"score": round(sum(p["score"] * p["weight"] for p in parts) / w, 1), "parts": parts}
    cw = cfg["category_weights"]
    tot_w = sum(cw[c] for c in cats)
    overall = sum(cats[c]["score"] * cw[c] for c in cats) / tot_w if tot_w else 0.0
    passed = all(g["ok"] for g in gates)
    return {"measures": m, "gates": gates, "passed": passed, "categories": cats,
            "overall": round(overall, 1), "overall_gated": round(overall if passed else overall * 0.5, 1)}


def score_policy(run_scores, cfg=None):
    """Mean of the per-run gated scores, category means, gate pass count."""
    cfg = cfg or json.loads(DEFAULT_CFG.read_text())
    if not run_scores:
        return None
    cats = {}
    for s in run_scores.values():
        for c, v in s["categories"].items():
            cats.setdefault(c, []).append(v["score"])
    return {"overall": round(sum(s["overall_gated"] for s in run_scores.values()) / len(run_scores), 1),
            "runs": len(run_scores), "passed": sum(1 for s in run_scores.values() if s["passed"]),
            "categories": {c: round(sum(v) / len(v), 1) for c, v in cats.items()}}
