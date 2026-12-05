"""Write protocol_cases.csv: one row per test case of the current protocol. usage: make_cases_csv.py OUT.csv"""
import csv
import json
import sys

import cases
import common
import terrains_v3 as T3
from report import BLOCKS

cols = ["id", "protocol", "block", "block_description", "terrain", "terrain_kind", "terrain_description", "world_size", "slope_deg",
        "robot_heading_deg", "feature_height_cm", "feature_density_per_m2", "step_period_m", "step_duty", "random_variation",
        "cross_slope_deg", "surface_changes", "name", "cmd_vx_mps", "cmd_vy_mps", "cmd_wz_radps", "after_vx_mps", "hold_s", "brake_s", "rep",
        "seed", "payload", "payload_type", "payload_mass_kg", "payload_x_cm", "payload_y_cm", "payload_z_cm", "motor_delay_ms",
        "sensor_delay_ms", "sensor_noise", "filtered_tilt", "push_force_N", "push_phase", "push_time_s", "push_side", "push_along",
        "push_height", "push_point_m", "push_dir", "dash_m"]
VER = {**{b: "v2" for b in "A1 A2 A3 B C Cs D E El F G H".split()}, **{b: "v3" for b in "IJKLM"}, **{b: "v4" for b in "NOPQ"}, "R": "v5"}
with open(sys.argv[1], "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for c in cases.make():
        t = common.TERRAINS[c["terrain"]]
        p = cases.PAYLOADS[c["payload"]]
        pu = c.get("push") or {}
        s = T3.SPECS.get(c["terrain"], {})
        kind = s.get("kind", "ramp" if t["slope"] else c["terrain"])
        h = s.get("h", 0.06 if kind.startswith("ramp_") else None)
        size = ("160 x 50 m" if s.get("fast") else ("110 x 80 m" if s.get("big") else "120 x 16 m")) if s else "infinite"
        tr = "; ".join(f"{a} to {b} at {x:g} m" for x, a, b in T3.transitions_of(c["terrain"]))
        w.writerow([c["id"], VER[c["block"]], c["block"], BLOCKS.get(c["block"], ""), c["terrain"], kind, s.get("desc", ""), size, t["slope"],
                    t["heading"], "" if h is None else round(100 * h, 1), s.get("density", ""), s.get("period", ""), s.get("duty", ""),
                    ("yes" if s.get("var") or kind == "potholes" else "") if s else "", s.get("deg", ""), tr, c["name"], *c["cmd"], c["after"][0],
                    c["hold"], c["brake"], c["rep"], c["seed"], c["payload"], p["type"], p.get("mass", 0), round(100 * p.get("x", 0), 1),
                    round(100 * p.get("y", 0), 1), round(100 * p.get("z", 0), 1), c["latency"], c["sensor_delay"], c["noise"], c["filt"],
                    pu.get("force", ""), pu.get("phase", ""), pu.get("t", ""), pu.get("side", ""), pu.get("along", ""), pu.get("height", ""),
                    json.dumps(pu.get("point")) if pu else "", json.dumps(pu.get("dir")) if pu else "", c.get("dash", "")])
