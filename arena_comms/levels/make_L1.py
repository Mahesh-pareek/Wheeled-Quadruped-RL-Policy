"""L1: the 4-7 m/s gallop band. Shoves <= 300 N (user directive); jerk variant j0 (step), r4 or r8 (0.04 / 0.08 s ramps,
see arena_suite.ramp_impulse). (OBJECTIVES.md section 1). Cruises with shoves, turns and brakes that start in the
band, and handovers into it (from slow, < 3.05) and out of it (to sprint, > 6.5), shoved near the handover.
    python -I make_L1.py <out_spec.json> [j0|r4|r8|r4e|r8e]      then arena_suite.py build <spec> <suite>"""
import json, sys
NOPAY = {"friction_scale": [0.35, 1.25], "actuator_scale": [0.85, 1.0],
         "sensor_std": {"base_ang_vel": [0, 0.02], "joint_vel_rel": [0, 0.08]},
         "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}}
SENS = {k: NOPAY[k] for k in ("sensor_std", "sensor_bias")}
JERK = sys.argv[2] if len(sys.argv) > 2 else "j0"
RAMP = {"j0": 0.0, "r4": 0.04, "r8": 0.08, "r4e": 0.04, "r8e": 0.08}[JERK]
EQ = JERK.endswith("e")   # equal-impulse control (same N*s as the step, longer push); r4/r8 keep the duration
imp = lambda t, f, d, pt=None: dict({"start_s": t, "duration_s": 0.1, "force_n": f, "direction": d, "frame": "world"},
                                     **({"point_base_m": pt} if pt else {}), **({"ramp_s": RAMP} if RAMP else {}), **({"equal_impulse": True} if EQ else {}))
tl = lambda *pts: [{"time_s": t, "cmd_vel": c} for t, c in pts]
sc = [
 # cruises in the band, shoved once the gait is settled
 {"id": "cruise5_shove300_side", "cmd_vel": [5.0, 0, 0], "duration_s": 9, "impulses": [imp(4.0, 300, [0, 1, 0])]},
 {"id": "cruise6_shove300_side_high", "cmd_vel": [6.0, 0, 0], "duration_s": 9, "impulses": [imp(4.0, 300, [0, -1, 0], [0.0, 0, 0.15])]},
 {"id": "cruise6p5_shove300_diag_rear", "cmd_vel": [6.5, 0, 0], "duration_s": 9, "impulses": [imp(4.0, 300, [-0.5, 0.866, 0], [-0.15, 0, 0.1])]},
 {"id": "cruise5p5_alternating_250x2", "cmd_vel": [5.5, 0, 0], "duration_s": 9, "impulses": [imp(4.0, 250, [0, 1, 0]), imp(4.25, 250, [0, -1, 0])]},
 # turns in the band (wz within deploy +-1)
 {"id": "turn6_wz0p8_shove300_out", "cmd_vel": [6.0, 0, 0.8], "duration_s": 9, "impulses": [imp(4.0, 300, [0, -1, 0])]},
 {"id": "turn_entry_at_5p5", "cmd_vel": [5.5, 0, 0], "duration_s": 9, "command_timeline": tl((0.0, [5.5, 0, 0]), (4.0, [5.5, 0, -1.0]))},
 # brakes that start in the band
 {"id": "brake6_to_0_shoved", "cmd_vel": [6.0, 0, 0], "duration_s": 9, "command_timeline": tl((0.0, [6.0, 0, 0]), (4.5, [0.0, 0, 0])),
  "impulses": [imp(4.6, 300, [0, 1, 0])]},
 {"id": "brake6p5_to_2_handover_slow", "cmd_vel": [6.5, 0, 0], "duration_s": 9, "command_timeline": tl((0.0, [6.5, 0, 0]), (4.5, [2.0, 0, 0])),
  "impulses": [imp(5.5, 300, [0, -1, 0])]},
 # handovers into and out of the band, shoved near the switch
 {"id": "accel2_to_6_through_3p05", "cmd_vel": [2.0, 0, 0], "duration_s": 10, "command_timeline": tl((0.0, [2.0, 0, 0]), (3.0, [6.0, 0, 0])),
  "impulses": [imp(3.6, 300, [0, 1, 0])]},
 {"id": "decel8p5_to_5_out_of_sprint", "cmd_vel": [8.5, 0, 0], "duration_s": 10, "command_timeline": tl((0.0, [8.5, 0, 0]), (5.0, [5.0, 0, 0])),
  "impulses": [imp(5.6, 300, [0, -1, 0])]},
 {"id": "accel5_to_7p5_into_sprint", "cmd_vel": [5.0, 0, 0], "duration_s": 10, "command_timeline": tl((0.0, [5.0, 0, 0]), (4.0, [7.5, 0, 0])),
  "impulses": [imp(5.0, 300, [0, 1, 0])]},
 # band + one other stressor
 {"id": "cruise6_grip0p5_shove300", "cmd_vel": [6.0, 0, 0], "duration_s": 9, "friction_scale": 0.5,
  "randomize": dict(SENS, payload_kg=[0, 5], payload_com_z=[0.1, 0.24], actuator_scale=[0.85, 1.0]), "impulses": [imp(4.0, 300, [0, 1, 0])]},
 {"id": "cruise5_7kg_offcentre_shove300", "cmd_vel": [5.0, 0, 0], "duration_s": 9, "payload_kg": 7, "payload_com_x": 0.05,
  "payload_com_y": 0.06, "payload_com_z": 0.2, "randomize": dict(NOPAY), "impulses": [imp(4.0, 300, [0, -1, 0])]},
 # upright only: tracking irrelevant, three shoves at 6 m/s
 {"id": "upright_only_cruise6_three_shoves300", "cmd_vel": [6.0, 0, 0], "duration_s": 9, "min_progress_fraction": 0.0,
  "impulses": [imp(3.5, 300, [0, 1, 0]), imp(4.3, 300, [0, -1, 0]), imp(5.1, 300, [0.5, 0.866, 0])]},
]
json.dump({"name": f"L1_{JERK}", "scenarios": sc}, open(sys.argv[1], "w"), indent=1)
