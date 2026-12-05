"""Generate a repeatable DHAV-1W terrain and physics scenario suite."""

from __future__ import annotations

import argparse
import os
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts._scene_builder import resolve_scene  # noqa: E402


_VARIATION_RANGES = {
    "payload_kg": [0.0, 3.0],
    "payload_com_x": [-0.05, 0.05],
    "payload_com_y": [-0.05, 0.05],
    "payload_com_z": [0.03, 0.10],
    "friction_scale": [0.65, 1.20],
    "actuator_scale": [0.80, 1.00],
    "push_vel_mps": [0.0, 0.45],
    "sensor_std": {
        "base_ang_vel": [0.0, 0.02],
        "joint_vel_rel": [0.0, 0.08],
    },
    "sensor_bias": {
        "base_ang_vel": [-0.01, 0.01],
        "joint_pos_rel": [-0.005, 0.005],
    },
}

_SCENARIOS = (
    ("flat_nominal", "flat", {
        "cmd_vel": [0.8, 0.0, 0.0], "duration_s": 10.0,
        "payload_kg": 0.0, "friction_scale": 1.0, "actuator_scale": 1.0,
    }),
    ("flat_loaded_low_grip_push", "flat", {
        "cmd_vel": [0.6, 0.0, 0.0], "duration_s": 10.0,
        "payload_kg": 2.5, "payload_com_z": 0.10,
        "friction_scale": 0.65, "actuator_scale": 0.80,
        "push_vel_mps": 0.35, "push_vel_dir": [0.0, 1.0, 0.0],
        "push_vel_start_s": 2.0,
    }),
    ("uneven_6cm", "uneven:0.06", {
        "cmd_vel": [0.5, 0.0, 0.0], "duration_s": 10.0,
        "payload_kg": 1.0, "friction_scale": 0.90, "actuator_scale": 0.90,
    }),
    ("stairs_8cm", "stairs:0.08", {
        "cmd_vel": [0.45, 0.0, 0.0], "duration_s": 10.0,
        "payload_kg": 0.0, "friction_scale": 1.0, "actuator_scale": 1.0,
    }),
    ("stairs_12cm_loaded", "stairs:0.12", {
        "cmd_vel": [0.4, 0.0, 0.0], "duration_s": 10.0,
        "payload_kg": 2.0, "payload_com_z": 0.10,
        "friction_scale": 0.80, "actuator_scale": 0.85,
        "push_vel_mps": 0.25, "push_vel_dir": [0.0, 1.0, 0.0],
        "push_vel_start_s": 3.0,
    }),
    ("drop_2m_landing", "drop:2.0", {
        "cmd_vel": [0.8, 0.0, 0.0], "duration_s": 10.0,
        "spawn_z": 2.45, "payload_kg": 0.0,
        "friction_scale": 1.0, "actuator_scale": 1.0,
    }),
    ("flat_coarse_timestep", "flat", {
        "cmd_vel": [0.8, 0.0, 0.0], "duration_s": 10.0,
        "sim_timestep": 0.001, "payload_kg": 0.0,
        "friction_scale": 1.0, "actuator_scale": 1.0,
    }),
    ("concave_potholes_14cm", "potholes:0.14", {
        "cmd_vel": [0.6, 0.0, 0.0], "duration_s": 12.0,
        "payload_kg": 1.5, "coverage_bounds_m": [-2.0, 10.0, -1.2, 1.2],
    }),
    ("moving_payload_com_xyz", "flat", {
        "cmd_vel": [1.0, 0.0, 0.0], "duration_s": 10.0,
        "payload_kg": 3.0, "payload_com_x": 0.03, "payload_com_y": -0.02,
        "payload_com_z": 0.12,
        "payload_motion": {"amplitude_x_m": 0.025, "amplitude_y_m": 0.05,
                           "amplitude_z_m": 0.015, "period_s": 2.8},
    }),
    ("two_consecutive_lateral_impulses", "flat", {
        "cmd_vel": [3.5, 0.0, 0.0], "duration_s": 8.0,
        "impulses": [
            {"start_s": 3.0, "duration_s": 0.1, "force_n": 250.0,
             "direction": [0.0, 1.0, 0.0]},
            {"start_s": 3.18, "duration_s": 0.1, "force_n": 250.0,
             "direction": [0.0, 1.0, 0.0]},
        ],
    }),
    ("spring_mass_oscillation", "flat", {
        "cmd_vel": [1.5, 0.0, 0.0], "duration_s": 12.0,
        "spring_mass": {"mass_kg": 0.8, "stiffness_n_m": 180.0,
                        "damping_n_s_m": 4.5, "initial_displacement_m": 0.06,
                        "travel_m": 0.15},
    }),
)


def build_suite() -> dict:
    """Materialize the scene wrappers and return their portable suite JSON."""
    scene_paths: dict[str, str] = {}
    for _, scene_token, _ in _SCENARIOS:
        if scene_token not in scene_paths:
            path = resolve_scene(scene_token, robot="dhav1w").resolve()
            scene_paths[scene_token] = Path(os.path.relpath(path, ROOT)).as_posix()

    scenarios = []
    for scenario_id, scene_token, values in _SCENARIOS:
        scenario = {
            "id": scenario_id,
            "model": scene_paths[scene_token],
            **values,
            "randomize": json.loads(json.dumps(_VARIATION_RANGES)),
            "notes": (
                "Nominal mode uses the explicit values above. Robustness and "
                "stress modes sample the recorded randomization ranges."
            ),
        }
        scenarios.append(scenario)
    return {
        "name": "DHAV-1W terrain and physics review suite",
        "scenarios": scenarios,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate terrain scene assets and a fixed DHAV-1W scenario suite."
    )
    parser.add_argument(
        "--out", default="backtester/examples/terrain_physics_suite.json",
        help="Suite JSON path (relative paths resolve from the repository root).",
    )
    args = parser.parse_args(argv)
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    suite = build_suite()
    out.write_text(json.dumps(suite, indent=2) + "\n", encoding="utf-8")
    terrains = sorted({Path(s["model"]).stem for s in suite["scenarios"]})
    print(f"Wrote {len(suite['scenarios'])} scenarios to {out}")
    print("Terrain scenes: " + ", ".join(terrains))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
