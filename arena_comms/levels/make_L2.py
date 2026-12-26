"""L2_brake_topheavy: brakes from high speed with a top-heavy 10 kg payload (pc-b's protocol finding: v5 8, v6 14,
pr50 0 falls on the payload block, all during the brake). Grip fixed at 1.0 and no actuator randomisation, so falls are
attributable to brake x payload; sensor noise kept. Brake at t = 7 s after the dash has reached speed. <= 300 N shoves.
    python -I make_L2.py <out_spec.json>      then arena_suite.py build <spec> <suite>"""
import json, sys
SENS = {"sensor_std": {"base_ang_vel": [0, 0.02], "joint_vel_rel": [0, 0.08]},
        "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}}
TB = 7.0
def sc(id_, v0, v1, kg=10.0, z=0.24, x=0.0, shove=None):
    s = {"id": id_, "cmd_vel": [v0, 0, 0], "duration_s": 12, "friction_scale": 1.0, "randomize": dict(SENS),
         "command_timeline": [{"time_s": 0.0, "cmd_vel": [v0, 0, 0]}, {"time_s": TB, "cmd_vel": [v1, 0, 0]}],
         "min_progress_fraction": 0.0}
    if kg:
        s.update(payload_kg=kg, payload_com_x=x, payload_com_y=0.0, payload_com_z=z)
    if shove:
        d, dt = shove
        s["impulses"] = [{"start_s": TB + dt, "duration_s": 0.1, "force_n": 300, "direction": d, "frame": "world"}]
    return s
scen = [
    sc("brake85_to0_10kg_z14", 8.5, 0.0, z=0.14),
    sc("brake85_to0_10kg_z24", 8.5, 0.0),
    sc("brake85_to0_10kg_z24_xfwd", 8.5, 0.0, x=0.07),
    sc("brake85_to0_10kg_z24_xback", 8.5, 0.0, x=-0.07),
    sc("brake85_to3_10kg_z24", 8.5, 3.0),
    sc("brake75_to0_10kg_z24", 7.5, 0.0),
    sc("brake65_to0_10kg_z24", 6.5, 0.0),
    sc("brake75_to0_5kg_z24", 7.5, 0.0, kg=5.0),
    sc("brake85_to0_10kg_z24_shove_side", 8.5, 0.0, shove=([0, 1, 0], 0.3)),
    sc("brake85_to0_10kg_z24_shove_from_behind", 8.5, 0.0, shove=([1, 0, 0], 0.3)),
    sc("brake85_to0_unloaded_control", 8.5, 0.0, kg=0.0),
    dict(sc("cruise85_10kg_z24_nobrake_control", 8.5, 8.5), id="cruise85_10kg_z24_nobrake_control"),
]
json.dump({"name": "L2_brake_topheavy", "scenarios": scen}, open(sys.argv[1], "w"), indent=1)
