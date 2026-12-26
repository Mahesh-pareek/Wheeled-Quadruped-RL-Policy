"""L3_rough_4to7: the user's focus via pc-c: 4-7 m/s on potholes, bumps, step waves, grass, gravel and loose objects,
every height/depth <= 10 cm, no ramps. Worlds: pc-c's terrains_v3 (PR #34, drivelab/evaluation/) around our robot header,
pc-c's grass/gravel flat scenes, and a loose-objects world (balls/blocks/logs <= 10 cm, free bodies). On the 6 m-wide
strips, coverage bounds are +-2.7 m so drifting off the strip counts as a coverage exit, not a fall.
    python -I make_L3.py <out_spec.json>"""
import json, sys
SENS = {"sensor_std": {"base_ang_vel": [0, 0.02], "joint_vel_rel": [0, 0.08]}, "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}}
RZ = dict(SENS, payload_kg=[0, 5], payload_com_z=[0.1, 0.24], actuator_scale=[0.85, 1.0])
STRIP = [-5.0, 115.0, -2.7, 2.7]
def w(id_, scene, v, h, strip=True, **kw):
    s = {"id": id_, "scene": scene, "scene_hmax_m": h, "cmd_vel": [v, 0, kw.pop("wz", 0.0)], "duration_s": 12,
         "friction_scale": 1.0, "randomize": dict(RZ)}
    if strip:
        s["coverage_bounds_m"] = STRIP
    s.update(kw)
    return s
imp = lambda t, d: {"start_s": t, "duration_s": 0.1, "force_n": 300, "direction": d, "frame": "world"}
sc = [
    w("holes6_dense_at5", "scene_v3_pot_down6_dense.xml", 5.0, 0.06),
    w("holes10_dense_at5", "scene_v3_pot_down10_dense.xml", 5.0, 0.10),
    w("bumps6_dense_at6", "scene_v3_pot_up6_dense.xml", 6.0, 0.06),
    w("bumps10_dense_at4p5", "scene_v3_pot_up10_dense.xml", 4.5, 0.10),
    w("steps6_p15_at5p5", "scene_v3_sq_h6_p15_d50.xml", 5.5, 0.06),
    w("steps10_var_at4p5", "scene_v3_sq_h10_var.xml", 4.5, 0.10),
    w("flat_to_holes_at6p5", "scene_v3_tr_flat_holes.xml", 6.5, 0.06),
    w("flat_to_rough_at6", "scene_v3_tr_flat_rough.xml", 6.0, 0.03),
    w("flat_to_grass_at6p5", "scene_v3_tr_flat_grass.xml", 6.5, 0.0),
    w("grass_at6_shove300_side", "scene_grass_flat.xml", 6.0, 0.0, strip=False, impulses=[imp(5.0, [0, 1, 0])]),
    w("gravel_at5p5_10kg_high", "scene_gravel_flat.xml", 5.5, 0.0, strip=False, payload_kg=10, payload_com_z=0.2,
      randomize=dict(SENS, actuator_scale=[0.85, 1.0])),
    w("loose_objects_at5", "scene_v3_loose_objects.xml", 5.0, 0.10, strip=False),
    w("loose_objects_at6p5", "scene_v3_loose_objects.xml", 6.5, 0.10, strip=False),
    w("holes6_dense_at6_shove300_side", "scene_v3_pot_down6_dense.xml", 6.0, 0.06, impulses=[imp(5.0, [0, -1, 0])]),
]
json.dump({"name": "L3_rough_4to7", "scenarios": sc}, open(sys.argv[1], "w"), indent=1)
