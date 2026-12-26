"""LG_loadgate: dataset for an observation-only heavy-load detector (pc-b's request). A: flat cruises at 4/5/6/7/8.5 m/s
x payload {none, 5 kg z0.2, 10 kg z0.14, 10 kg z0.24 x+0.07, 10 kg z0.24 x-0.07, 10 kg z0.2 y0.07}. B: unloaded
false-positive traps (300 N shoves while cruising, low grip, weak motors, grass, gravel, holes, steps, shoved and plain
brakes, a turn). Sensor noise is the only randomisation, so payload labels are exact. Run with extract_obs.py (eval_obs.sh).
    python -I make_LG.py <out_spec.json>"""
import json, sys
SENS = {"sensor_std": {"base_ang_vel": [0, 0.02], "joint_vel_rel": [0, 0.08]}, "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}}
def s(id_, v, scene=None, h=0.0, kg=0.0, x=0.0, y=0.0, z=0.2, **kw):
    d = {"id": id_, "cmd_vel": [v, 0, kw.pop("wz", 0.0)], "duration_s": 12, "friction_scale": kw.pop("fr", 1.0),
         "randomize": dict(SENS), "min_progress_fraction": 0.0}
    if scene: d.update(scene=scene, scene_hmax_m=h)
    if kg: d.update(payload_kg=kg, payload_com_x=x, payload_com_y=y, payload_com_z=z)
    d.update(kw); return d
imp = lambda t, dirn: {"start_s": t, "duration_s": 0.1, "force_n": 300, "direction": dirn, "frame": "world"}
sc = []
for v in (4.0, 5.0, 6.0, 7.0, 8.5):
    tag = str(v).replace(".", "p")
    sc += [s(f"A_{tag}_none", v), s(f"A_{tag}_5kg_z20", v, kg=5),
           s(f"A_{tag}_10kg_z14", v, kg=10, z=0.14), s(f"A_{tag}_10kg_z24_xfwd", v, kg=10, z=0.24, x=0.07),
           s(f"A_{tag}_10kg_z24_xback", v, kg=10, z=0.24, x=-0.07), s(f"A_{tag}_10kg_z20_yside", v, kg=10, y=0.07)]
sc += [s("B_5_shoves_side", 5.0, impulses=[imp(5.0, [0, 1, 0]), imp(8.0, [0, -1, 0])]),
       s("B_6_shoves_side", 6.0, impulses=[imp(5.0, [0, 1, 0]), imp(8.0, [0, -1, 0])]),
       s("B_7_shoves_side", 7.0, impulses=[imp(5.0, [0, -1, 0]), imp(8.0, [0, 1, 0])]),
       s("B_6_shove_rear", 6.0, impulses=[imp(6.0, [1, 0, 0])]),
       s("B_6_lowgrip", 6.0, fr=0.5), s("B_6_weakmotors", 6.0, actuator_scale=0.85),
       s("B_6_grass", 6.0, scene="scene_grass_flat.xml"), s("B_5p5_gravel", 5.5, scene="scene_gravel_flat.xml"),
       s("B_5_holes6", 5.0, scene="scene_v3_pot_down6_dense.xml", h=0.06, coverage_bounds_m=[-5, 115, -2.7, 2.7]),
       s("B_5p5_steps6", 5.5, scene="scene_v3_sq_h6_p15_d50.xml", h=0.06, coverage_bounds_m=[-5, 115, -2.7, 2.7]),
       s("B_brake6_shoved", 6.0, command_timeline=[{"time_s": 0.0, "cmd_vel": [6.0, 0, 0]}, {"time_s": 7.0, "cmd_vel": [0.0, 0, 0]}],
         impulses=[imp(7.1, [0, 1, 0])]),
       s("B_brake85", 8.5, command_timeline=[{"time_s": 0.0, "cmd_vel": [8.5, 0, 0]}, {"time_s": 7.0, "cmd_vel": [0.0, 0, 0]}]),
       s("B_turn6", 6.0, wz=0.8), s("B_4_shove_side", 4.0, impulses=[imp(6.0, [0, 1, 0])])]
json.dump({"name": "LG_loadgate", "scenarios": sc}, open(sys.argv[1], "w"), indent=1)
