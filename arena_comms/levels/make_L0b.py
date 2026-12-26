import json, sys
NOPAY = {"friction_scale": [0.35, 1.25], "actuator_scale": [0.85, 1.0],
         "sensor_std": {"base_ang_vel": [0, 0.02], "joint_vel_rel": [0, 0.08]},
         "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}}
SENS = {k: NOPAY[k] for k in ("sensor_std", "sensor_bias")}
imp = lambda t, f, d, pt=None: dict({"start_s": t, "duration_s": 0.1, "force_n": f, "direction": d, "frame": "world"},
                                     **({"point_base_m": pt} if pt else {}))
sc = [
 {"id": "full_speed_flat_8", "cmd_vel": [8.0, 0, 0], "duration_s": 10},
 {"id": "full_speed_lowgrip_7p5", "cmd_vel": [7.5, 0, 0], "duration_s": 10, "friction_scale": 0.5,
  "randomize": dict(SENS, payload_kg=[0, 5], payload_com_x=[-0.07, 0.07], payload_com_y=[-0.07, 0.07], payload_com_z=[0.1, 0.24], actuator_scale=[0.85, 1.0])},
 {"id": "lat_impulse_300_at_6", "cmd_vel": [6.0, 0, 0], "duration_s": 9, "impulses": [imp(4.0, 300, [0, 1, 0], [0.1, 0, 0.12])]},
 {"id": "double_diag_impulse_at_4", "cmd_vel": [4.0, 0, 0], "duration_s": 9,
  "impulses": [imp(3.5, 300, [0.5, 0.866, 0]), imp(3.7, 300, [-0.5, -0.866, 0])]},
 {"id": "payload_9kg_offcentre_at_6", "cmd_vel": [6.0, 0, 0], "duration_s": 10, "payload_kg": 9,
  "payload_com_x": 0.06, "payload_com_y": -0.06, "payload_com_z": 0.2, "randomize": dict(NOPAY)},
 {"id": "weak_motors_7kg_at_5", "cmd_vel": [5.0, 0, 0], "duration_s": 10, "actuator_scale": 0.8, "payload_kg": 7,
  "payload_com_z": 0.2, "randomize": dict(SENS, friction_scale=[0.35, 1.25])},
 {"id": "grip_drop_at_6", "cmd_vel": [6.0, 0, 0], "duration_s": 10, "friction_scale": 1.0,
  "friction_timeline": [{"time_s": 0.0, "scale": 1.0}, {"time_s": 4.0, "scale": 0.35}], "randomize": dict(SENS, payload_kg=[0, 5], payload_com_z=[0.1, 0.24], actuator_scale=[0.85, 1.0])},
 {"id": "brake_while_pushed_from_7", "cmd_vel": [7.0, 0, 0], "duration_s": 10,
  "command_timeline": [{"time_s": 0.0, "cmd_vel": [7.0, 0, 0]}, {"time_s": 5.0, "cmd_vel": [0.0, 0, 0]}], "impulses": [imp(5.1, 300, [0, -1, 0])]},
 {"id": "curb_10cm_at_4", "scene": "scene_adv_curb_10cm.xml", "scene_hmax_m": 0.10, "cmd_vel": [4.0, 0, 0], "duration_s": 10},
 {"id": "rubble_8cm_at_3", "scene": "scene_stride_it30v2_rubble0.08.xml", "scene_hmax_m": 0.08, "cmd_vel": [3.0, 0, 0], "duration_s": 12},
 {"id": "roots_6cm_at_5", "scene": "scene_adv_root_6cm.xml", "scene_hmax_m": 0.06, "cmd_vel": [5.0, 0, 0], "duration_s": 10},
 {"id": "upright_only_stand_shove300_8kg", "cmd_vel": [0.0, 0, 0], "duration_s": 8, "payload_kg": 8, "payload_com_z": 0.24,
  "payload_com_y": 0.05, "impulses": [imp(3.0, 300, [0, 1, 0], [0, 0, 0.15])], "min_progress_fraction": 0.0, "randomize": dict(NOPAY)},
]
json.dump({"name": "L0b", "scenarios": sc}, open(sys.argv[1], "w"), indent=1)
