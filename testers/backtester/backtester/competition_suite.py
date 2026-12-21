import argparse
import json
import math
import os
from pathlib import Path
import xml.etree.ElementTree as ET

from scripts._scene_builder import build_uneven_scene, resolve_scene, write_scene


ROOT = Path(__file__).resolve().parents[1]


def slope_scene(angle):
    flat = resolve_scene("flat", robot="dhav1w")
    tree = ET.parse(flat)
    geom = tree.getroot().find(".//geom[@name='floor']")
    half = math.radians(angle) / 2
    geom.set("quat", f"{math.cos(half)} 0 {-math.sin(half)} 0")
    path = flat.with_name(f"scene_competition_slope_{'up' if angle >= 0 else 'down'}_{abs(angle):g}.xml")
    tree.write(path, encoding="unicode")
    return path


def build_suite(profile="quick", split="tune"):
    held_out = split == "holdout"
    grip = 0.4 if held_out else 0.5
    cases = []
    ranges = {
        "payload_kg": [0, 10], "payload_com_x": [-0.07, 0.07],
        "payload_com_y": [-0.07, 0.07], "payload_com_z": [0.10, 0.24],
        "friction_scale": [0.35, 1.25], "actuator_scale": [0.85, 1.0],
        "sensor_std": {"base_ang_vel": [0, 0.02], "joint_vel_rel": [0, 0.08]},
        "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]},
    }

    def add(name, category, command, duration=8.0, terrain="flat", **kwargs):
        if isinstance(terrain, Path):
            model = terrain
        elif isinstance(terrain, (int, float)):
            model = slope_scene(terrain)
        else:
            model = resolve_scene(terrain, robot="dhav1w")
        cases.append({
            "id": f"{split}_{name}", "category": category,
            "model": Path(os.path.relpath(model, ROOT)).as_posix(),  # relative to testers/backtester/, as the runner resolves it
            "cmd_vel": command, "duration_s": duration,
            "sim_timestep": 0.005, "terminate_on_safety": True,
            "randomize": json.loads(json.dumps(ranges)), **kwargs,
        })
        if "friction_timeline" in kwargs:
            cases[-1]["randomize"].pop("friction_scale")

    if profile == "dash":
        for speed in (2.0, 3.5, 4.5, 5.0):
            for mass in (0, 5, 10):
                add(f"dash_{speed}_{mass}kg", "dash", [speed, 0, 0], duration=100,
                    target_distance_m=100, payload_kg=mass,
                    friction_scale=grip if mass == 10 else 1.0)
    elif profile == "stress":
        add("drop_2m", "stress", [0.8, 0, 0], duration=10, terrain="drop:2.0", spawn_z=2.45)
        add("steep_uphill", "stress", [1.0, 0, 0], terrain=20)
        add("moving_push", "stress", [2.0, 0, 0], push_force_n=250,
            push_dir=[0, 1, 0], push_start_s=3.0, push_dur_s=0.1)
        add("high_speed_consecutive_lateral_impulses", "stress", [3.5, 0, 0], duration=8,
            impulses=[
                {"start_s": 3.0, "duration_s": 0.1, "force_n": 250,
                 "direction": [0, 1, 0], "frame": "world"},
                {"start_s": 3.18, "duration_s": 0.1, "force_n": 250,
                 "direction": [0, 1, 0], "frame": "world"},
            ])
        add("off_center_lateral_impulse_at_speed", "stress", [2.5, 0, 0],
            duration=8, impulses=[
                {"start_s": 3.0, "duration_s": 0.1, "force_n": 250,
                 "direction": [0, 1, 0], "frame": "world",
                 "point_base_m": [0.0, 0.0, 0.12]},
            ], notes="250 N lateral stress push applied 12 cm above the base-frame origin to include a moment arm.")
        add("spring_mass_oscillation", "stress", [2.0, 0, 0], duration=10,
            spring_mass={"mass_kg": 0.8, "stiffness_n_m": 180,
                         "damping_n_s_m": 4.5, "initial_displacement_m": 0.06,
                         "travel_m": 0.15})
        add("10kg_payload_extension", "stress", [0.8, 0, 0], duration=10,
            payload_kg=10, payload_com_x=0.07, payload_com_y=-0.07,
            payload_com_z=0.24,
            notes="10 kg at the far COM corner (x +7, y -7 cm, z 0.24 m); the guidelines require at least 10 kg.")
        cases[-1]["randomize"]["payload_kg"] = [10, 10]
    elif profile == "visual":
        add("loaded_low_grip_speed_and_braking", "robustness", [0, 0, 0], duration=16,
            payload_kg=10, payload_com_y=0.05, friction_scale=0.45,
            command_timeline=[{"time_s": 0, "cmd_vel": [0, 0, 0]},
                              {"time_s": 1, "cmd_vel": [3.0, 0, 0]},
                              {"time_s": 7, "cmd_vel": [2.0, 0, 0.45]},
                              {"time_s": 11, "cmd_vel": [0, 0, 0]}])
        add("loaded_uphill_standing_push", "stability", [0, 0, 0], duration=10,
            terrain=10, payload_kg=10, payload_com_y=-0.05, friction_scale=0.55,
            push_force_n=250, push_dir=[0, 1, 0], push_start_s=3, push_dur_s=0.1)
    elif profile == "long":
        for speed in (1.0, 2.0, 3.5, 5.0):
            add(f"sustained_speed_{speed:g}", "speed", [speed, 0, 0], duration=20)
        for speed, mass in ((3.5, 0), (5.0, 10)):
            add(f"100m_dash_{speed:g}_{mass}kg", "speed", [speed, 0, 0],
                duration=100, target_distance_m=100, payload_kg=mass,
                payload_com_y=0.04 if mass else 0.0,
                friction_scale=0.5 if mass else 1.0)
        add("payload_5kg", "robustness", [2, 0, 0], duration=18, payload_kg=5)
        add("payload_10kg_asymmetric", "robustness", [2, 0, 0], duration=18,
            payload_kg=10, payload_com_y=0.05)
        add("payload_10kg_low_grip_frontier", "robustness", [3.5, 0, 0],
            duration=18, payload_kg=10, payload_com_y=-0.05, friction_scale=0.45)
        add("loaded_friction_transition", "robustness", [2, 0, 0], duration=20,
            payload_kg=10, payload_com_y=0.04, friction_scale=1.0,
            friction_timeline=[{"time_s": 0, "scale": 1.0},
                               {"time_s": 10, "scale": 0.45}])
        for sign, label in ((1, "left"), (-1, "right")):
            add(f"turn_{label}", "control", [2, 0, sign * 0.5], duration=16)
            add(f"lateral_{label}", "control", [0, sign * 0.5, 0], duration=12)
        add("accelerate_turn_brake", "control", [0, 0, 0], duration=18,
            command_timeline=[{"time_s": 0, "cmd_vel": [0, 0, 0]},
                              {"time_s": 1, "cmd_vel": [2.5, 0, 0]},
                              {"time_s": 7, "cmd_vel": [2.0, 0, 0.5]},
                              {"time_s": 12, "cmd_vel": [0, 0, 0]}])
        add("uphill_10deg", "terrain", [1, 0, 0], duration=16, terrain=10)
        add("downhill_10deg", "terrain", [1, 0, 0], duration=16, terrain=-10)
        height, seed = (0.08, 731) if held_out else (0.06, 19)
        rough = write_scene(build_uneven_scene(noise_height=height, seed=seed),
                            f"scene_competition_rough_long_{split}.xml", robot="dhav1w")
        add("rough_terrain", "terrain", [1, 0, 0], duration=8, terrain=rough,
            coverage_bounds_m=[-7.5, 7.5, -7.5, 7.5])
        add("10cm_steps", "terrain", [0.6, 0, 0], duration=16, terrain="stairs:0.10",
            coverage_bounds_m=[-0.5, 14.0, -0.9, 0.9])
        add("standing_250n_push", "stability", [0, 0, 0], duration=10,
            push_force_n=250, push_dir=[0, 1, 0], push_start_s=3, push_dur_s=0.1)
        add("loaded_standing_250n_push", "stability", [0, 0, 0], duration=10,
            payload_kg=10, payload_com_y=0.05, friction_scale=0.65,
            push_force_n=250, push_dir=[0, -1, 0], push_start_s=3, push_dur_s=0.1)
    else:
        # Keep the quick profile inside the baseline deploy.yaml envelope. The
        # higher-speed frontier probes remain in full/dash/long suites.
        speed = 0.5 if profile == "quick" else (1.2 if held_out else 1.0)
        add("forward_reference", "speed", [0.3 if profile == "quick" else speed, 0, 0])
        if profile == "quick":
            add("in_envelope_forward_max", "speed", [speed, 0, 0])
        elif profile == "full":
            add("rolling_frontier", "speed", [3.7 if held_out else 3.5, 0, 0])
        add("loaded_low_grip", "robustness", [speed, 0, 0], payload_kg=10,
            payload_com_y=-0.05 if held_out else 0.04, friction_scale=grip)
        for sign, label in ((1, "left"), (-1, "right")):
            add(f"turn_{label}", "control", [speed, 0, sign * 0.5])
        add("start_brake", "control", [0, 0, 0], duration=9,
            command_timeline=[{"time_s": 0, "cmd_vel": [0, 0, 0]},
                              {"time_s": 1, "cmd_vel": [0.5 if profile == "quick" else (2.2 if held_out else 2), 0, 0]},
                              {"time_s": 5, "cmd_vel": [0, 0, 0]}])
        add("standing_push", "stability", [0, 0, 0], push_force_n=250,
            push_dir=[0, -1 if held_out else 1, 0], push_start_s=2, push_dur_s=0.1)
        height, seed = (0.08, 731) if held_out else (0.06, 19)
        rough = write_scene(build_uneven_scene(noise_height=height, seed=seed),
                            f"scene_competition_rough_{split}.xml", robot="dhav1w")
        add("rough", "terrain", [speed, 0, 0], duration=6, terrain=rough,
            coverage_bounds_m=[-7.5, 7.5, -7.5, 7.5])
        add("step", "terrain", [0.5 if profile == "quick" else 0.6, 0, 0], terrain="stairs:0.10",
            coverage_bounds_m=[-0.5, 14.0, -0.9, 0.9])
        if profile == "full":
            add("10cm_steps_at_speed", "terrain", [2.0, 0, 0], duration=12,
                terrain="stairs:0.10", coverage_bounds_m=[-0.5, 14.0, -0.9, 0.9],
                notes="Square-edged 10 cm staircase at 2 m/s; a terrain stress proxy.")
            for speed in (2.0, 4.5, 5.0):
                add(f"speed_{speed}", "speed", [speed, 0, 0], duration=12)
            for angle in (-12 if held_out else -10, 12 if held_out else 10):
                add(f"slope_{angle}", "terrain", [1, 0, 0], terrain=angle)
            add("wet_marble_low_grip", "terrain", [1.2, 0, 0], duration=10,
                terrain=f"surface:wet_marble:{731 if held_out else 19}",
                notes="Low-grip surface point; the guidelines say friction cannot be assumed. The coefficient is not measured.")
            for sign in (-1, 1):
                add(f"lateral_{sign}", "control", [0, sign * 0.5, 0])
                add(f"yaw_{sign}", "control", [0, 0, sign * 0.6])
            add("reverse", "control", [-0.5, 0, 0])
            add("friction_transition", "robustness", [2, 0, 0], duration=10,
                friction_timeline=[{"time_s": 0, "scale": 1.0}, {"time_s": 4, "scale": grip}])
            add("moving_com_proxy", "proxy", [1, 0, 0], payload_kg=10,
                payload_com_x=0.03, payload_com_y=-0.02, payload_com_z=0.12,
                dynamic_payload={
                    "mass_kg": 0.8,
                    "stiffness_n_m": [140, 100, 180],
                    "damping_n_s_m": [5.0, 4.0, 4.5],
                    "travel_m": [0.06, 0.08, 0.12],
                    "initial_displacement_m": [0.025, -0.05, 0.06],
                },
                notes="Dynamically coupled 3-axis spring-mass payload; stiffness/mount values are declared engineering assumptions.")
            potholes = resolve_scene("potholes:0.14", robot="dhav1w")
            add("concave_potholes", "terrain", [0.8, 0, 0], duration=10,
                terrain=potholes, coverage_bounds_m=[-2, 10, -1.2, 1.2])
            add("high_speed_consecutive_lateral_impulses", "stress", [3.5, 0, 0],
                duration=8, impulses=[
                    {"start_s": 3.0, "duration_s": 0.1, "force_n": 250,
                     "direction": [0, 1, 0], "frame": "world"},
                    {"start_s": 3.18, "duration_s": 0.1, "force_n": 250,
                     "direction": [0, 1, 0], "frame": "world"},
                ], notes="Two 250 N x 0.1 s lateral impulses at speed; simulation stress only.")
            add("off_center_lateral_impulse_at_speed", "stress", [2.5, 0, 0],
                duration=8, impulses=[
                    {"start_s": 3.0, "duration_s": 0.1, "force_n": 250,
                     "direction": [0, 1, 0], "frame": "world",
                     "point_base_m": [0.0, 0.0, 0.12]},
                ], notes="250 N lateral stress push applied 12 cm above the base-frame origin to include a moment arm.")
            add("spring_mass_balance", "robustness", [1.5, 0, 0], duration=12,
                spring_mass={"mass_kg": 0.8, "stiffness_n_m": 180,
                             "damping_n_s_m": 4.5, "initial_displacement_m": 0.06,
                             "travel_m": 0.15})
    suite = {"name": f"Clarification-aligned {profile} {split}", "schema_version": 2,
             "split": split, "scenarios": cases,
             "notes": "Terrain friction and load mount properties are uncalibrated engineering proxies. Payload x/y samples span +/-7 cm and z samples 0.10-0.24 m in the base frame, an explicit interpretation of the organizer's unresolved COM reference. Dynamic payload and moving/repeated push rows are simulation stress extensions."}
    return suite


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=("quick", "full", "dash", "stress", "visual", "long"), default="quick")
    parser.add_argument("--split", choices=("tune", "holdout"), default="tune")
    parser.add_argument("--out")
    args = parser.parse_args()
    path = Path(args.out or f"backtester/examples/{args.profile}_{args.split}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    suite = build_suite(args.profile, args.split)
    path.write_text(json.dumps(suite, indent=2) + "\n")
    print(f"Generated {len(suite['scenarios'])} scenarios: {path}")


if __name__ == "__main__":
    main()
