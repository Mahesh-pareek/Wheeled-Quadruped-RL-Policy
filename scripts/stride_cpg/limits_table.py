"""Collect limits_eval.py runs (metrics.json + limits.json per run folder) into one table.

  python scripts/stride_cpg/limits_table.py <root with one folder per policy> [--md out.md] [--json out.json]
"""
import argparse
import json
import re
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("root")
ap.add_argument("--md")
ap.add_argument("--json")
args = ap.parse_args()

rows = []
for lim in sorted(Path(args.root).glob("*/*/limits.json")):
    run = lim.parent
    met = json.loads((run / "metrics.json").read_text())
    L = json.loads(lim.read_text())
    s, m = met["summary"], met["meta"]
    name = run.name
    cond = re.sub(r"^\d{8}_\d{6}_", "", name).replace("scene_flat", "flat").replace("w19_football_field", "grass")
    J = L["joints"]
    legs = {k: v for k, v in J.items() if not k.endswith("wheel")}
    knees = {k: v for k, v in J.items() if k.endswith("calf")}
    wheels = {k: v for k, v in J.items() if k.endswith("wheel")}
    sc = L["self_collision"]
    worst_stop = min(legs.items(), key=lambda kv: kv[1]["margin_hard_rad"])
    rows.append({
        "policy": run.parent.name, "condition": cond, "end": m["end_reason"],
        "t100_s": None if s.get("time_to_finish_s") is None else round(s["time_to_finish_s"], 1),
        "vmax": round(s["v_max_mps"], 2), "drift_m": round(s["drift"]["lateral_at_end_m"], 1),
        "tilt_max_deg": round(s["stability"]["max_tilt_deg"], 1),
        "self_contact_ms": round(1000 * sc["contact_time_s"], 1), "self_events": len(sc["events"]),
        "self_pairs": ", ".join(list(sc["pairs"])[:3]),
        "min_clear_mm": None if sc.get("min_clearance_m") is None else round(1000 * sc["min_clearance_m"], 1),
        "min_clear_pair": sc.get("min_clearance_pair", ""),
        "hard_stop_margin_rad": worst_stop[1]["margin_hard_rad"], "hard_stop_joint": worst_stop[0],
        "outside_soft_pct": round(100 * max(v["outside_soft_frac"] for v in legs.values()), 2),
        "knee_speed_frac": max(v["speed_frac_of_limit"] for v in knees.values()),
        "leg_over_speed_pct": round(100 * max(v["over_speed_limit_frac"] for v in legs.values()), 2),
        "hip_thigh_tau_peak_frac": max(v["tau_peak_frac"] for k, v in legs.items() if not k.endswith("calf")),
        "knee_tau_peak_frac": max(v["tau_peak_frac"] for v in knees.values()),
        "over_measured_pct": round(100 * max(v["over_measured_frac"] for v in legs.values()), 2),
        "wheel_over_40_pct": round(100 * max(v["over_speed_limit_frac"] for v in wheels.values()), 1),
        "hip_angle_max_rad": max(max(abs(v["q_min"]), abs(v["q_max"])) for k, v in legs.items() if k.endswith("hip")),
    })

cols = ["policy", "condition", "end", "t100_s", "vmax", "drift_m", "tilt_max_deg", "self_contact_ms", "self_events",
        "min_clear_mm", "hard_stop_margin_rad", "hard_stop_joint", "outside_soft_pct", "knee_speed_frac",
        "hip_thigh_tau_peak_frac", "knee_tau_peak_frac", "over_measured_pct", "wheel_over_40_pct", "hip_angle_max_rad"]
lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
for r in rows:
    lines.append("| " + " | ".join("" if r[c] is None else str(r[c]) for c in cols) + " |")
print("\n".join(lines))
if args.md:
    Path(args.md).write_text("\n".join(lines) + "\n")
if args.json:
    Path(args.json).write_text(json.dumps(rows, indent=1))
