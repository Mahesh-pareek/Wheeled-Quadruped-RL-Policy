"""Generate tiered, reproducible outdoor terrain robustness suites."""

from __future__ import annotations

import argparse
import os
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtester.terrain_catalog import surface_names, surface_profile  # noqa: E402
from scripts._scene_builder import resolve_scene  # noqa: E402


RANDOMIZATION = {
    "payload_kg": [0.0, 5.0],
    "payload_com_x": [-0.07, 0.07],
    "payload_com_y": [-0.07, 0.07],
    "payload_com_z": [0.10, 0.24],
    "friction_scale": [0.8, 1.2],
    "actuator_scale": [0.85, 1.0],
    "sensor_std": {"base_ang_vel": [0.0, 0.02], "joint_vel_rel": [0.0, 0.08]},
    "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]},
}

TRANSITIONS = (("pavement", "gravel"), ("grass", "wood"),
               ("grass", "wet_grass"), ("grass", "wet_marble"))


def build_suite(tier: str = "regression", split: str = "tune") -> dict:
    """Materialize scenes and return portable suite JSON for a requested tier."""
    if tier not in {"smoke", "regression", "robustness", "stress", "visual"}:
        raise ValueError(f"unknown terrain suite tier {tier!r}")
    if split not in {"tune", "holdout"}:
        raise ValueError("split must be 'tune' or 'holdout'")
    held_out = split == "holdout"
    terrain_seed = 731 if held_out else 19
    scenarios = []

    def add(scenario_id, family, surface_types, token, command, *, duration=10.0,
            payload=0.0, friction=1.0, randomize=True, coverage=None, spawn_x=0.0,
            timeline=None, category="terrain", notes=None,
            payload_com_x=0.0, payload_com_y=0.0, payload_com_z=0.10):
        model = resolve_scene(token, robot="dhav1w").resolve()
        values = {
            "id": f"{split}_{scenario_id}", "model": Path(os.path.relpath(model, ROOT)).as_posix(),
            "category": category, "terrain_family": family,
            "surface_types": list(surface_types), "cmd_vel": command,
            "duration_s": duration, "payload_kg": payload,
            "payload_com_x": payload_com_x, "payload_com_y": payload_com_y,
            "payload_com_z": payload_com_z,
            "spawn_x": spawn_x,
            "friction_scale": friction, "actuator_scale": 1.0,
            "sim_timestep": 0.005, "terminate_on_safety": True,
            "randomize": json.loads(json.dumps(RANDOMIZATION)) if randomize else {},
            "terrain_profile_evidence": [surface_profile(name)["evidence"]
                                          for name in surface_types],
        }
        if coverage is not None:
            values["coverage_bounds_m"] = coverage
        if timeline:
            values["command_timeline"] = timeline
        if notes:
            values["notes"] = notes
        scenarios.append(values)

    if tier == "smoke":
        for family in ("pavement", "grass", "gravel"):
            add(f"{family}_cruise", family, [family],
                f"surface:{family}:{terrain_seed}", [0.5, 0, 0], duration=3.0,
                randomize=False)
    elif tier in ("regression", "robustness"):
        selected = list(surface_names())
        for family in selected:
            seed = terrain_seed + selected.index(family)
            add(f"{family}_cruise", family, [family], f"surface:{family}:{seed}",
                [0.8, 0, 0], duration=12.0, payload=1.0 if family in ("sand", "gravel", "mud") else 0.0,
                coverage=[-11.5, 11.5, -3.5, 3.5])
            add(f"{family}_maneuver", family, [family], f"surface:{family}:{seed}",
                [0, 0, 0], duration=16.0, payload=2.0,
                coverage=[-11.5, 11.5, -3.5, 3.5],
                timeline=[{"time_s": 0, "cmd_vel": [0, 0, 0]},
                          {"time_s": 1, "cmd_vel": [1.5, 0, 0]},
                          {"time_s": 6, "cmd_vel": [1.0, 0, 0.35]},
                          {"time_s": 9.5, "cmd_vel": [0, 0, 0]}])

        for index, (left, right) in enumerate(TRANSITIONS):
            family = f"transition_{left}_to_{right}"
            add(family, "transition", [left, right],
                f"transition:{left}:{right}:{terrain_seed + index}", [1.0, 0, 0],
                duration=20.0, payload=1.0, spawn_x=-8.0,
                coverage=[-19.5, 19.5, -2.5, 2.5])

        for angle in (-10, 10):
            add(f"grass_slope_{angle:+d}", "slope", ["grass"],
                f"slope:grass:{angle}", [0.5, 0, 0], duration=12.0)

        # Retain geometric terrain and slope coverage alongside material cases.
        add("uneven_ground", "uneven", ["dirt"], "uneven:0.06", [0.6, 0, 0],
            duration=12.0, coverage=[-7.5, 7.5, -7.5, 7.5])
        add("stairs_10cm", "stairs", ["wood"], "stairs:0.10", [0.5, 0, 0],
            duration=16.0, coverage=[-0.5, 14.0, -0.9, 0.9])
        add("concave_potholes_14cm", "concave_potholes", ["dirt"],
            "potholes:0.14", [0.6, 0, 0], duration=12.0,
            coverage=[-2.0, 10.0, -1.2, 1.2],
            notes="Two tiled, concave bowl profiles; geometry is a deterministic height-map proxy.")

    elif tier == "stress":
        for family in ("gravel", "sand", "mud", "wet_grass"):
            add(f"loaded_low_grip_{family}", family, [family],
                f"surface:{family}:{terrain_seed + 30}", [1.2, 0, 0], duration=9.0,
                payload=5.0, friction=0.7, category="stress")
        add("deep_concave_potholes_20cm", "concave_potholes", ["dirt"],
            "potholes:0.20", [0.8, 0, 0], duration=12.0, payload=3.0,
            coverage=[-2.0, 10.0, -1.2, 1.2], category="stress",
            notes="Deep tiled bowl profiles; evaluate as a geometry stress case.")
        add("10kg_payload_extension", "wet_marble", ["wet_marble"],
            f"surface:wet_marble:{terrain_seed + 70}", [0.8, 0, 0],
            duration=10.0, payload=10.0, friction=1.0,
            payload_com_x=0.07, payload_com_y=-0.07, payload_com_z=0.24,
            category="stress",
            notes="10 kg payload and extreme assumed base-frame offset; stress/presentation only, with no official extra points.")
        scenarios[-1]["randomize"]["payload_kg"] = [10.0, 10.0]
    elif tier == "visual":
        for left, right in TRANSITIONS:
            family = f"transition_{left}_to_{right}"
            add(f"review_{family}", "transition", [left, right],
                f"transition:{left}:{right}:{terrain_seed + 50}", [0, 0, 0],
                duration=16.0, payload=2.0, randomize=False, spawn_x=-8.0,
                coverage=[-19.5, 19.5, -2.5, 2.5],
                timeline=[{"time_s": 0, "cmd_vel": [0, 0, 0]},
                          {"time_s": 1, "cmd_vel": [1.2, 0, 0]},
                          {"time_s": 7, "cmd_vel": [0.8, 0, 0.3]},
                          {"time_s": 12, "cmd_vel": [0, 0, 0]}])

    return {
        "name": f"DHAV-1W outdoor terrain {tier} {split}",
        "schema_version": 3, "split": split, "tier": tier,
        "terrain_gate_min_pass_rate": 0.90,
        "notes": (
            "Tune and holdout use distinct scene seeds. Surface contact parameters are engineering assumptions. "
            "Sand and mud are compliant-contact proxies and do not model granular sinkage, soil shear failure, "
            "water flow, or vegetation deformation."
        ),
        "scenarios": scenarios,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate tiered outdoor terrain evaluation suites.")
    parser.add_argument("--tier", choices=("smoke", "regression", "robustness", "stress", "visual"), default="regression")
    parser.add_argument("--split", choices=("tune", "holdout"), default="tune")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    output = Path(args.out or f"backtester/examples/terrain_{args.tier}_{args.split}.json")
    if not output.is_absolute():
        output = ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    suite = build_suite(args.tier, args.split)
    output.write_text(json.dumps(suite, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(suite['scenarios'])} scenarios to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
