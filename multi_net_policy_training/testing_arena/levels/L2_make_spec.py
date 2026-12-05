"""L2: router seams around the first routers' hand-over (0.3-0.8 m/s), shoves at the hand-over, braking into the band.

    python -I L2_make_spec.py L1.spec.json L2.spec.json

Reproduces the checked-in L2.spec.json exactly (L2.suite.json is built from it).
"""
import copy, json, sys
L1 = {s["id"]: s for s in json.load(open(sys.argv[1]))["scenarios"]}
STOCK = copy.deepcopy(L1["full8_double_shove"]["randomize"])
SENS = {"sensor_std": STOCK["sensor_std"], "sensor_bias": STOCK["sensor_bias"]}
def rz(**kw):
    d = copy.deepcopy(STOCK); d.update(kw); return d
R10 = copy.deepcopy(L1["upright_flat_shoves_10kg"]["randomize"])      # 10 kg, COM z .24, mu .35/1.25, motors .85/1
SHOVES3 = copy.deepcopy(L1["upright_flat_shoves_10kg"]["impulses"])    # 400/400/350 N at 3/4/5 s
def stair(t, v):  # staircase timeline
    return [{"time_s": round(a, 3), "cmd_vel": list(b)} for a, b in zip(t, v)]
STAIRS = {"category": "terrain", "model": L1["stairs_3ms_heavy"]["model"],
          "coverage_bounds_m": L1["stairs_3ms_heavy"]["coverage_bounds_m"]}
sc = []
# --- router seams: 10 kg standing shove block, one command axis changed each
# the L1 shove block with a yaw command switched on just before the shoves and off after them
up = copy.deepcopy(L1["upright_flat_shoves_10kg"]); up["id"] = "seam_wz_toggle_shoves_10kg"
up["command_timeline"] = [{"time_s": 0, "cmd_vel": [0, 0, 0]}, {"time_s": 2.9, "cmd_vel": [0, 0, 0.6]},
                          {"time_s": 4.6, "cmd_vel": [0, 0, 0]}]
sc.append(up)
for sid, cmd in (("seam_vy_shoves_10kg", [0, 0.5, 0]), ("seam_wz_shoves_10kg", [0, 0, 0.6]),
                 ("seam_blend55_shoves_10kg", [0.55, 0, 0])):
    s = copy.deepcopy(L1["upright_flat_shoves_10kg"]); s["id"] = sid; s["cmd_vel"] = cmd
    s["command_timeline"] = [{"time_s": 0, "cmd_vel": cmd}]; sc.append(s)
# --- band crossing
t = [0.0]; v = [[0, 0, 0]]
for k in range(7):                      # 0 <-> 1.0 every 2 s
    t.append(1.0 + 2 * k); v.append([1.0 if k % 2 == 0 else 0.0, 0, 0])
sc.append({"id": "seam_stopgo_hard3", "scene": "hard3", "cmd_vel": [0, 0, 0], "duration_s": 15,
           "randomize": rz(), "command_timeline": stair(t, v)})
t = [0.0]; v = [[0, 0, 0]]
up_vals = [round(0.05 * i, 2) for i in range(1, 21)]          # 0.05 .. 1.0 every 0.3 s
for i, x in enumerate(up_vals): t.append(1.0 + 0.3 * i); v.append([x, 0, 0])
dn = up_vals[::-1][1:] + [0.0]                                 # 0.95 .. 0 every 0.3 s
for i, x in enumerate(dn): t.append(1.0 + 0.3 * 20 + 0.3 * i); v.append([x, 0, 0])
sc.append({"id": "seam_ramp_band_slosh", "category": "stress", "cmd_vel": [0, 0, 0], "duration_s": 15,
           "randomize": rz(), "command_timeline": stair(t, v),
           "spring_mass": {"mass_kg": 3.0, "stiffness_n_m": 300, "damping_n_s_m": 1.5,
                           "initial_displacement_m": 0.1, "travel_m": 0.15}})
s = {"id": "seam_band06_stairs", **copy.deepcopy(STAIRS), "cmd_vel": [0, 0, 0], "duration_s": 14,
     "randomize": rz(), "command_timeline": stair([0, 1.0], [[0, 0, 0], [0.6, 0, 0]])}
sc.append(s)
# --- shove at the hand-over (10 kg block)
SH = {"duration_s": 0.15, "force_n": 400, "direction": [0, 1, 0], "frame": "base", "point_base_m": [0.15, 0, 0.15]}
sc.append({"id": "seam_handover_up_shove_10kg", "category": "stress", "cmd_vel": [0, 0, 0], "duration_s": 9,
           "randomize": copy.deepcopy(R10), "command_timeline": stair([0, 3.0], [[0, 0, 0], [2.0, 0, 0]]),
           "impulses": [dict(SH, start_s=3.1)]})
sc.append({"id": "seam_handover_brake_shove_10kg", "category": "stress", "cmd_vel": [2.0, 0, 0], "duration_s": 10,
           "randomize": copy.deepcopy(R10), "command_timeline": stair([0, 5.0], [[2.0, 0, 0], [0, 0, 0]]),
           "impulses": [dict(SH, start_s=5.5), dict(SH, start_s=6.0, direction=[0, -1, 0], point_base_m=[-0.15, 0, 0.15])]})
# --- full speed into the band (8 = stride / it21b_spd envelope; 7 twin for the 7.0 policies)
for v0 in (8.0, 7.0):
    sc.append({"id": f"full{int(v0)}_brake_into_band", "category": "stress", "cmd_vel": [v0, 0, 0], "duration_s": 12,
               "randomize": rz(), "command_timeline": stair([0, 6.0], [[v0, 0, 0], [0.25, 0, 0]]),
               "impulses": [{"start_s": 9.5, "duration_s": 0.12, "force_n": 300, "direction": [0, 1, 0], "frame": "world"}]})
# --- hip_calf contacts: L1's off-centre loaded case with the shove mirrored
m = copy.deepcopy(L1["full7_offcentre_loaded"]); m["id"] = "full7_offcentre_loaded_mirror"
m["impulses"][0]["direction"] = [0, -1, 0]; sc.append(m)
# --- wheel_hip / spike_thigh contacts: L1's hard0_weakmotor_shove with the shove replaced by a turn
w = copy.deepcopy(L1["hard0_weakmotor_shove"]); w["id"] = "hard0_weakmotor_turn"; w.pop("model", None)
w["scene"] = "hard0"; w["cmd_vel"] = [3.0, 0, 0.6]; w.pop("impulses"); w.pop("coverage_bounds_m", None); w.pop("category", None)
sc.append(w)
spec = {"name": "L2",
        "terrain": [{"key": "hard3", "args": ["--hard", "--seed", "3", "--size", "30"]},
                    {"key": "hard0", "args": ["--hard", "--seed", "0", "--size", "30"]}],
        "scenarios": sc}
json.dump(spec, open(sys.argv[2], "w"), indent=1)
print(len(sc), [s["id"] for s in sc])
