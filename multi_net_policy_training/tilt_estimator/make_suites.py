"""make_suites.py <out dir> <n scenarios per file> <n files> <seed> [pushes]: training suites for the IMU estimator.
pushes (round 3): 0-3 body pushes per scenario (150-450 N, 0.08-0.18 s, mostly sideways, at +-0.15 m / 0.1-0.2 m up on
the body), payload 0-8 kg with its centre up to 0.24 m high, 15 s scenarios, mostly flat ground plus 10 cm stairs.
Random command timelines (accelerate / cruise / brake / sideways / turn, 1.5-5 s segments, 25 s per scenario) on scenes the
realistic evaluation suite does not use, with its randomisation (actuator strength, friction, payload, sensor noise)."""
import json, random, sys
from pathlib import Path
out, n, files, seed = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
PUSH = len(sys.argv) > 5 and sys.argv[5] == "pushes"
X = "../../xterra_loco/mjlab/assets/dhav1w/xmls/"  # relative to testers/backtester/, where the back-tester resolves paths
SCENES = ["scene_flat_backtester.xml"] * 6 + ["scene_org_flat.xml"] * 2 + [
    "scene_org_uneven.xml", "scene_competition_rough_tune.xml", "scene_competition_slope_up_5.xml",
    "scene_competition_slope_down_5.xml", "scene_competition_slope_up_10.xml", "scene_competition_slope_down_10.xml",
    "scene_surface_grass_s19.xml", "scene_surface_gravel_s19.xml", "scene_surface_dirt_s22.xml", "scene_soft_mud_firm_s1.xml",
    "scene_soft_dry_sand_s1.xml", "scene_slope_grass_up_10p0.xml", "scene_slope_grass_down_8p0.xml"]
RAND = {"actuator_scale": [0.85, 1.0], "friction_scale": [0.35, 1.25], "payload_com_x": [-0.07, 0.07],
        "payload_com_y": [-0.07, 0.07], "payload_com_z": [0.1, 0.24], "payload_kg": [0, 5],
        "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}, "sensor_std": {"base_ang_vel": [0, 0.02], "joint_vel_rel": [0, 0.08]}}
RAND_P = dict(RAND, payload_kg=[0, 8], payload_com_z=[0.1, 0.24])
SCENES_P = ["scene_flat_backtester.xml"] * 8 + ["scene_stairs_h10.xml", "scene_org_uneven.xml"]
rng = random.Random(seed)
def pushes(dur):
    out = []
    for _ in range(rng.choice([0, 1, 1, 2, 2, 3])):
        d = rng.choice([[0, 1, 0], [0, -1, 0]] * 3 + [[1, 0, 0], [-1, 0, 0], [0.7071, 0.7071, 0], [0.7071, -0.7071, 0]])
        out.append({"start_s": round(rng.uniform(1.0, dur - 1.0), 2), "duration_s": round(rng.uniform(0.08, 0.18), 2),
                    "force_n": round(rng.uniform(150, 450)), "direction": d, "frame": "base",
                    "point_base_m": [round(rng.uniform(-0.15, 0.15), 2), 0, round(rng.uniform(0.1, 0.2), 2)]})
    out = sorted(out, key=lambda p: p["start_s"]); keep = []
    for p in out:   # the back-tester needs ordered, non-overlapping pushes: drop one that starts before the last ends
        if not keep or p["start_s"] >= round(keep[-1]["start_s"] + keep[-1]["duration_s"], 2): keep.append(p)
    return keep
def timeline():
    t, tl, v = 0.0, [], 0.0
    tl.append({"time_s": 0.0, "cmd_vel": [0.0, 0.0, 0.0]})
    t = rng.uniform(0.3, 1.0)
    while t < (14.0 if PUSH else 24.0):
        r = rng.random()
        if r < 0.45: v = rng.choice([8.5, 8.5, 8.0, 7.5, 7.0, 6.0, 5.0])        # fast
        elif r < 0.7: v = rng.uniform(0.5, 6.5)
        elif r < 0.85: v = 0.0                                                   # brake to stop
        else: v = rng.uniform(-1.0, 0.0) if rng.random() < 0.3 else rng.uniform(1.0, 4.0)
        vy = rng.choice([0.0] * 5 + [0.5, -0.5, 0.3, -0.3]) if abs(v) < 6 else 0.0
        wz = rng.choice([0.0] * 5 + [0.5, -0.5, 1.0, -1.0])
        tl.append({"time_s": round(t, 2), "cmd_vel": [round(v, 2), vy, wz]})
        t += rng.uniform(1.5, 5.0)
    return tl
out.mkdir(parents=True, exist_ok=True)
for f in range(files):
    sc = []
    for i in range(n):
        tl = timeline()
        sc.append({"id": f"imu_{seed}_{f:02d}_{i:03d}", "category": "imu_train", "model": X + rng.choice(SCENES_P if PUSH else SCENES),
                   "duration_s": 15.0 if PUSH else 25.0, "cmd_vel": [0, 0, 0], "command_timeline": tl, "friction_scale": 1.0, "payload_kg": 0,
                   "randomize": RAND_P if PUSH else RAND, "sim_timestep": 0.005, "terminate_on_safety": True})
        if PUSH: sc[-1]["impulses"] = pushes(15.0)
    json.dump({"name": f"imu_train_{seed}_{f:02d}", "schema_version": 2, "split": "train", "scenarios": sc},
              open(out / f"imu_train_{seed}_{f:02d}.json", "w"), indent=1)
print(f"{files} files x {n} scenarios -> {out}")
