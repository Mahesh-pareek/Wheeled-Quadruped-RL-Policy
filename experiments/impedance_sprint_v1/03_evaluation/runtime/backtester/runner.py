"""Run reproducible policy-backtest suites using the repository sim2sim engine."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np
from backtester.noise_model import ObservationNoiseModel
from backtester.scenario import validate_scenario


ROOT = Path(__file__).resolve().parents[1]
DRIVER = ROOT / "scripts" / "sim2sim_mujoco_dhav1w.py"
CHANNEL_DIMS = {
    "base_ang_vel": 3,
    "projected_gravity": 3,
    "joint_pos_rel": 16,
    "joint_vel_rel": 16,
}
RANDOMIZABLE = {
    "payload_kg", "payload_com_z", "friction_scale", "actuator_scale",
    "push_force_n", "push_vel_mps", "payload_com_x", "payload_com_y",
    "wheel_loss_scale", "action_delay_s", "wheel_action_delay_s", "obs_delay_s",
    "rolling_scale", "soil_scale",
}
DELAY_FIELDS = ("action_delay_s", "wheel_action_delay_s", "obs_delay_s")
SENSOR_RANDOMIZATION = ("sensor_std", "sensor_bias", "sensor_walk")
# Solver settings per --physics preset. "organisers" is what the organisers'
# scripts/sim2sim_mujoco_dhav1w.py on main runs: dhav1w.xml's own
# <option timestep="0.0005" integrator="RK4" impratio="100"/>, untouched.
# "team" is this backtester's old default; "training" is mjlab's
# (implicitfast, 5 ms, impratio 10 in env_cfgs.py).
PHYSICS_PRESETS = {
    "organisers": {"sim_timestep": 0.0005, "impratio": 100.0, "integrator": "rk4", "solver": "newton"},
    "team": {"sim_timestep": 0.005, "impratio": 10.0, "integrator": "rk4", "solver": "newton"},
    "training": {"sim_timestep": 0.005, "impratio": 10.0, "integrator": "implicitfast", "solver": "newton"},
}
INTEGRATOR_CHOICES = ("mjcf", "rk4", "implicitfast", "implicit", "euler")
SOLVER_CHOICES = ("mjcf", "newton", "cg", "pgs")
FALL_RULES = ("roll_pitch", "tilt", "either")
SUMMARY_FIELDS = [
    "leg_motor_law", "leg_braking_law",
    "case_id", "scenario_id", "mode", "trial", "seed", "status",
    "return_code", "fell", "fell_at_s", "cmd_vx", "achieved_vx_mean",
    "vx_err_rms", "pitch_abs_max", "saturated_frac_worst_joint",
    "energy_J", "error",
    "category", "safety_pass", "mission_success",
    "cot_abs", "cot_positive", "cot_signed",
    "progress_fraction", "finish_100m_s", "max_tilt_deg", "lateral_excursion_m",
    "finish_cot_abs", "finish_cot_signed",
    "vy_rmse_mps", "yaw_rmse_radps", "failure_reasons",
    "max_sustained_forward_2s_mps", "mechanical_energy_abs_J",
    "mechanical_energy_positive_J", "mechanical_energy_signed_J",
    "coverage_pass", "terrain_exit_s",
    "mean_vx_body_mps", "mean_vy_body_mps", "mean_yaw_rate_radps",
    "time_to_80pct_command_s", "max_command_overspeed_mps",
    "policy_dt_s", "physics_timestep_s",
    "action_score_mean_0_100", "action_score_p10_0_100",
    "action_scores_n", "action_good_fraction", "action_watch_fraction",
    "action_poor_fraction",
    "mission_failure_reasons", "terrain_family", "terrain_gate_pass",
    "command_envelope_status", "max_roll_abs_deg", "max_pitch_abs_deg",
    "hw_strict", "calf_no_load_ratio_max", "no_load_overspeed_fraction",
    "joint_limit_violation_max_rad",
    "integrator", "solver", "solver_iterations", "ls_iterations", "impratio", "fall_rule", "fell_roll_pitch_rule_at_s",
    "fell_tilt_rule_at_s", "action_delay_s", "wheel_action_delay_s", "obs_delay_s",
    "attitude_estimator", "attitude_error_max_deg", "attitude_error_mean_deg",
    "rolling_scale", "soil_scale", "media", "media_wheel_sinkage_max_m",
    "media_compaction_resistance_mean_N", "media_plough_steps",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def json_write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(clean_json(value), indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8")
    tmp.replace(path)


def clean_json(value):
    if isinstance(value, dict):
        return {k: clean_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean_json(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def append_jsonl(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(value, sort_keys=True, allow_nan=True) + "\n")


def sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def package_version(name: str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def git_revision() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def git_worktree_dirty() -> bool | None:
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True,
        )
        return bool(result.stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        return None


def resolve_path(value: str | Path, *, base: Path = ROOT) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return path.resolve()


def slug(value: str) -> str:
    result = re.sub(r"[^A-Za-z0-9_-]+", "-", value.strip()).strip("-_").lower()
    return result[:48] or "scenario"


def stable_seed(base, scenario_id, trial):
    value = f"{base}:{scenario_id}:{trial}"
    return int.from_bytes(hashlib.sha256(value.encode()).digest()[:4], "little")


def load_suite(path: Path) -> dict:
    suite = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(suite, dict) or not isinstance(suite.get("scenarios"), list):
        raise ValueError("suite JSON must be an object with a 'scenarios' array")
    # Old suites may still carry the retired local-composite configuration.
    # Ignore it so it cannot create a second score path.
    for retired_field in ("score_name", "score_weights", "score_note"):
        suite.pop(retired_field, None)
    if not suite["scenarios"]:
        raise ValueError("suite must contain at least one scenario")
    ids = []
    for item in suite["scenarios"]:
        if not isinstance(item, dict) or not item.get("id"):
            raise ValueError("each scenario must be an object with a non-empty 'id'")
        ids.append(str(item["id"]))
        validate_scenario(item)
        cmd = item.get("cmd_vel", [0.5, 0.0, 0.0])
        if (not isinstance(cmd, (list, tuple)) or len(cmd) != 3 or
                not all(math.isfinite(float(v)) for v in cmd)):
            raise ValueError(f"scenario {item['id']!r} cmd_vel must have 3 finite values")
        duration = float(item.get("duration_s", 6.0))
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"scenario {item['id']!r} duration_s must be positive")
        for field in ("cmd_pose", "push_dir", "push_vel_dir"):
            if field in item and (not isinstance(item[field], (list, tuple)) or
                                  len(item[field]) != 3 or
                                  not all(math.isfinite(float(v)) for v in item[field])):
                raise ValueError(f"scenario {item['id']!r} {field} must have 3 finite values")
        for field in ("payload_kg", "payload_com_z", "spawn_x", "spawn_y",
                      "spawn_z", "spawn_yaw", "spawn_surface_z", "sim_timestep",
                      "impratio",
                      "friction_scale", "actuator_scale", "wheel_loss_scale",
                      "push_force_n", "push_start_s", "push_dur_s",
                      "push_vel_mps", "push_vel_start_s", "rolling_scale", "soil_scale", *DELAY_FIELDS):
            if field in item and item[field] is not None and not math.isfinite(float(item[field])):
                raise ValueError(f"scenario {item['id']!r} {field} must be finite")
        for field in DELAY_FIELDS:
            if field in item and not 0 <= float(item[field]) <= 0.5:
                raise ValueError(f"scenario {item['id']!r} {field} must be within [0, 0.5] s")
        if item.get("solver") not in (None, *SOLVER_CHOICES):
            raise ValueError(f"scenario {item['id']!r} solver must be one of {SOLVER_CHOICES}")
        if item.get("integrator") not in (None, *INTEGRATOR_CHOICES):
            raise ValueError(f"scenario {item['id']!r} integrator must be one of {INTEGRATOR_CHOICES}")
        if item.get("attitude_estimator") not in (None, "truth", "mahony"):
            raise ValueError(f"scenario {item['id']!r} attitude_estimator must be truth/mahony")
        if item.get("fall_rule") not in (None, *FALL_RULES):
            raise ValueError(f"scenario {item['id']!r} fall_rule must be one of {FALL_RULES}")
        if float(item.get("payload_kg", 0.0)) < 0:
            raise ValueError(f"scenario {item['id']!r} payload_kg cannot be negative")
        if float(item.get("friction_scale", 1.0)) <= 0:
            raise ValueError(f"scenario {item['id']!r} friction_scale must be positive")
        if float(item.get("actuator_scale", 1.0)) <= 0:
            raise ValueError(f"scenario {item['id']!r} actuator_scale must be positive")
        if float(item.get("push_dur_s", 0.1)) < 0:
            raise ValueError(f"scenario {item['id']!r} push_dur_s cannot be negative")
        if item.get("sim_timestep") is not None and float(item["sim_timestep"]) <= 0:
            raise ValueError(f"scenario {item['id']!r} sim_timestep must be positive")
        if item.get("impratio") is not None and float(item["impratio"]) <= 0:
            raise ValueError(f"scenario {item['id']!r} impratio must be positive")
        if item.get("actuator_model") not in (None, "auto", "dcmotor", "ideal"):
            raise ValueError(f"scenario {item['id']!r} actuator_model must be auto/dcmotor/ideal")
        if item.get("leg_motor_law") not in (None, "legacy", "measured_p50"):
            raise ValueError("leg_motor_law must be legacy/measured_p50")
        if item.get("leg_braking_law") not in (None, "plateau", "mirrored"):
            raise ValueError("leg_braking_law must be plateau/mirrored")
        if float(item.get("wheel_loss_scale", 1.0)) <= 0:
            raise ValueError(f"scenario {item['id']!r} wheel_loss_scale must be positive")
        if item.get("overspeed_torque") not in (None, "brake", "coast", "clamp"):
            raise ValueError(f"scenario {item['id']!r} overspeed_torque must be brake/coast/clamp")
        if "hw_strict" in item and not isinstance(item["hw_strict"], bool):
            raise ValueError(f"scenario {item['id']!r} hw_strict must be true/false")
        extra = set(item) - {
            "id", "model", "cmd_vel", "cmd_pose", "duration_s", "spawn_x",
            "spawn_y", "spawn_z", "spawn_yaw", "spawn_surface_z",
            "payload_kg", "payload_com_z", "friction_scale", "actuator_scale",
            "sim_timestep", "impratio", "push_force_n",
            "push_dir", "push_start_s", "push_dur_s", "push_vel_mps",
            "push_vel_dir", "push_vel_start_s", "actuator_model",
            "wheel_loss_scale", "overspeed_torque", "hw_strict", "leg_motor_law", "leg_braking_law",
            "randomize", "notes",
            "category", "command_timeline", "friction_timeline", "payload_motion",
            "impulses", "spring_mass", "dynamic_payload",
            "payload_com_x", "payload_com_y", "target_distance_m",
            "terminate_on_safety", "min_progress_fraction",
            "coverage_bounds_m",
            "terrain_family", "surface_types", "terrain_profile_evidence",
            "integrator", "solver", "attitude_estimator", "fall_rule", *DELAY_FIELDS,
            "rolling_scale", "soil_scale",
        }
        if extra:
            raise ValueError(f"scenario {item['id']!r} has unsupported fields: {sorted(extra)}")
        if "terrain_family" in item and not isinstance(item["terrain_family"], str):
            raise ValueError(f"scenario {item['id']!r} terrain_family must be a string")
        if "surface_types" in item and (
                not isinstance(item["surface_types"], list) or not item["surface_types"] or
                not all(isinstance(value, str) and value for value in item["surface_types"])):
            raise ValueError(f"scenario {item['id']!r} surface_types must be a non-empty string list")
        if "terrain_profile_evidence" in item and not isinstance(item["terrain_profile_evidence"], list):
            raise ValueError(f"scenario {item['id']!r} terrain_profile_evidence must be a list")
        randomize = item.get("randomize", {})
        if not isinstance(randomize, dict):
            raise ValueError(f"scenario {item['id']!r} randomize must be an object")
        allowed = RANDOMIZABLE | set(SENSOR_RANDOMIZATION)
        unknown = set(randomize) - allowed
        if unknown:
            raise ValueError(f"scenario {item['id']!r} has unsupported randomization: {sorted(unknown)}")
        for name, bounds in randomize.items():
            if name in RANDOMIZABLE:
                low, high = _range(bounds, name)
                if name in ("friction_scale", "actuator_scale", "wheel_loss_scale") and low <= 0:
                    raise ValueError(f"{name} randomization must stay positive")
                if name == "soil_scale" and low <= 0:
                    raise ValueError("soil_scale randomization must stay positive")
                if name == "rolling_scale" and low < 0:
                    raise ValueError("rolling_scale randomization must stay non-negative")
                if name in ("payload_kg", "push_force_n", "push_vel_mps", *DELAY_FIELDS) and low < 0:
                    raise ValueError(f"{name} randomization must stay non-negative")
                if name in DELAY_FIELDS and high > 0.5:
                    raise ValueError(f"{name} randomization must stay within 0.5 s")
            else:
                if not isinstance(bounds, dict) or set(bounds) - CHANNEL_DIMS.keys():
                    raise ValueError(f"invalid sensor channels in {name}")
                for channel, channel_range in bounds.items():
                    low, high = _range(channel_range, channel)
                    if name in ("sensor_std", "sensor_walk") and low < 0:
                        raise ValueError(f"{name} cannot be negative")
    if len(ids) != len(set(ids)):
        raise ValueError("scenario IDs must be unique")
    gate_rate = float(suite.get("terrain_gate_min_pass_rate", 0.90))
    if not math.isfinite(gate_rate) or not 0.0 < gate_rate <= 1.0:
        raise ValueError("terrain_gate_min_pass_rate must be in (0, 1]")
    suite["terrain_gate_min_pass_rate"] = gate_rate
    return suite


def resolve_physics(args) -> dict:
    """Solver settings for this run: the preset, with explicit flags on top."""
    if args.physics == "scenario":
        base = {"sim_timestep": 0.005, "impratio": 10.0, "integrator": "mjcf", "solver": "mjcf"}
    else:
        base = dict(PHYSICS_PRESETS[args.physics])
    for key in ("sim_timestep", "impratio", "integrator", "solver"):
        if getattr(args, key) is not None:
            base[key] = getattr(args, key)
    if not math.isfinite(base["sim_timestep"]) or base["sim_timestep"] <= 0:
        raise ValueError("sim-timestep must be positive and finite")
    if not math.isfinite(base["impratio"]) or base["impratio"] <= 0:
        raise ValueError("impratio must be positive and finite")
    if base["sim_timestep"] > 0.01:
        raise ValueError("sim-timestep above 10 ms is not a usable contact step")
    base["sim_timestep"] = float(base["sim_timestep"])
    base["impratio"] = float(base["impratio"])
    base["forced"] = args.physics != "scenario"
    return base


def _range(value, label: str) -> tuple[float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{label} must be [minimum, maximum]")
    low, high = float(value[0]), float(value[1])
    if not math.isfinite(low) or not math.isfinite(high) or low > high:
        raise ValueError(f"{label} must contain finite ordered bounds")
    return low, high


def _draw(bounds, rng: np.random.Generator, mode: str, trial: int,
          stream: int) -> float:
    low, high = _range(bounds, "randomization range")
    if mode == "robustness":
        return float(rng.uniform(low, high))
    return float(low if (trial + stream) % 2 == 0 else high)


def realize_scenario(scenario: dict, mode: str, trial: int,
                     seed: int) -> tuple[dict, dict | None]:
    """Return an explicit case scenario and optional sensor model config."""
    result = {k: v for k, v in scenario.items() if k != "randomize"}
    randomize = scenario.get("randomize", {}) if mode != "nominal" else {}
    rng = np.random.default_rng(seed)
    realized = {}
    sensor_ranges = {}

    for stream, (name, bounds) in enumerate(sorted(randomize.items())):
        if name in RANDOMIZABLE:
            value = _draw(bounds, rng, mode, trial, stream)
            if name in ("payload_kg", "friction_scale", "actuator_scale", "wheel_loss_scale") and value <= 0:
                if name == "payload_kg" and value == 0:
                    pass
                else:
                    raise ValueError(f"randomized {name} must be positive")
            result[name] = value
            realized[name] = value
        elif name in SENSOR_RANDOMIZATION:
            if not isinstance(bounds, dict):
                raise ValueError(f"randomize.{name} must map channels to ranges")
            sensor_ranges[name] = bounds

    noise_config = None
    channels = {}
    sensor_std = sensor_ranges.get("sensor_std", {})
    sensor_bias = sensor_ranges.get("sensor_bias", {})
    sensor_walk = sensor_ranges.get("sensor_walk", {})
    for channel in sorted(set(sensor_std) | set(sensor_bias) | set(sensor_walk)):
        if channel not in CHANNEL_DIMS:
            raise ValueError(f"unknown sensor channel {channel!r}")
        dim = CHANNEL_DIMS[channel]
        std_level = 0.0
        bias = np.zeros(dim, dtype=np.float64)
        if channel in sensor_std:
            stream = len(realized) + len(channels)
            std_level = _draw(sensor_std[channel], rng, mode, trial, stream)
            if std_level < 0:
                raise ValueError(f"sensor std for {channel} cannot be negative")
        if channel in sensor_bias:
            low, high = _range(sensor_bias[channel], f"sensor_bias.{channel}")
            if mode == "robustness":
                bias = rng.uniform(low, high, size=dim)
            else:
                bias = np.asarray([
                    low if (trial + len(realized) + j) % 2 == 0 else high
                    for j in range(dim)
                ], dtype=np.float64)
        walk_level = 0.0
        if channel in sensor_walk:
            # Drawn after std/bias so suites without sensor_walk keep their draws.
            stream = len(realized) + len(channels) + 1
            walk_level = _draw(sensor_walk[channel], rng, mode, trial, stream)
        if std_level or np.any(bias) or walk_level:
            channels[channel] = {"std": [std_level] * dim,
                                 "bias": bias.tolist()}
            if walk_level:
                channels[channel]["walk"] = [walk_level] * dim
    if channels:
        noise_config = {"seed": int(seed), "channels": channels}
        realized["sensor_noise"] = noise_config
    return result, {"randomized": realized, "sensor_noise": noise_config}


def _case_summary(case: dict, status: str, return_code: int | None,
                  metrics: dict | None, error: str | None = None) -> dict:
    metrics = metrics or {}
    stability = metrics.get("stability") or {}
    totals = metrics.get("totals") or {}
    tracking = metrics.get("tracking") or {}
    scenario = case["scenario"]
    return {
        "case_id": case["case_id"], "scenario_id": case["scenario_id"],
        "mode": case["mode"], "trial": case["trial"], "seed": case["seed"],
        "status": status, "return_code": return_code,
        "command_envelope_status": case.get("command_envelope_status", "unknown"),
        "terrain_family": scenario.get("terrain_family"), "terrain_gate_pass": False,
        "fell": stability.get("fell"), "fell_at_s": stability.get("fell_at_s"),
        "cmd_vx": (scenario.get("cmd_vel") or [0])[0],
        "achieved_vx_mean": tracking.get("achieved_vx_mean"),
        "vx_err_rms": tracking.get("vx_err_rms"),
        "pitch_abs_max": stability.get("pitch_abs_max"),
        "saturated_frac_worst_joint": totals.get("saturated_frac_worst_joint"),
        "energy_J": totals.get("energy_J"), "error": error,
    }


def _command_envelope_status(scenario: dict, deploy_data: dict) -> str:
    """Check every requested twist against the bounds exported for this policy."""
    block = deploy_data.get("twist_command") if isinstance(deploy_data, dict) else None
    if not isinstance(block, dict):
        return "unknown"
    axes = ("lin_vel_x", "lin_vel_y", "ang_vel_z")
    if any(not isinstance(block.get(axis), (list, tuple)) or len(block[axis]) != 2
           for axis in axes):
        return "unknown"
    commands = [scenario.get("cmd_vel", [0.5, 0.0, 0.0])]
    commands.extend(entry["cmd_vel"] for entry in scenario.get("command_timeline", []))
    for command in commands:
        if any(float(value) < float(block[axis][0]) - 1e-9 or
               float(value) > float(block[axis][1]) + 1e-9
               for value, axis in zip(command, axes)):
            return "outside_deploy_range"
    return "within_deploy_range"


def _write_summary_csv(out: Path, rows: list[dict]) -> None:
    path = out / "summary.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _statistics(values: list[float]) -> dict | None:
    arr = np.asarray([v for v in values if v is not None and math.isfinite(float(v))],
                     dtype=np.float64)
    if not len(arr):
        return None
    return {"n": int(len(arr)), "mean": float(np.mean(arr)),
            "median": float(np.median(arr)), "p05": float(np.percentile(arr, 5)),
            "p95": float(np.percentile(arr, 95)), "min": float(np.min(arr)),
            "max": float(np.max(arr))}


def _wilson_interval(successes: int, trials: int, z: float = 1.96) -> list[float] | None:
    if trials <= 0:
        return None
    p = successes / trials
    z2 = z * z
    denom = 1.0 + z2 / trials
    center = (p + z2 / (2.0 * trials)) / denom
    half = (z * math.sqrt((p * (1.0 - p) / trials) + z2 / (4.0 * trials * trials))) / denom
    return [max(0.0, center - half), min(1.0, center + half)]


def _write_aggregate(out: Path, manifest: dict, rows: list[dict]) -> None:
    completed = [r for r in rows if r["status"] == "completed"]
    fallen = [r for r in completed if r["fell"] is True]
    total_cases = len(manifest.get("expected_case_ids", rows))
    metrics = {
        "mode": manifest["mode"], "cases_total": total_cases,
        "cases_completed": len(completed),
        "cases_failed": sum(r["status"] == "failed" for r in rows),
        "fall_count": len(fallen),
        "fall_rate": (len(fallen) / len(completed)) if completed else None,
        "fall_rate_95ci": _wilson_interval(len(fallen), len(completed)),
        "command_envelope_status_counts": dict(Counter(
            row.get("command_envelope_status", "unknown") for row in rows)),
        "statistics": {
            key: _statistics([r.get(key) for r in completed])
            for key in ("achieved_vx_mean", "vx_err_rms", "pitch_abs_max",
                        "saturated_frac_worst_joint", "energy_J", "action_score_mean_0_100",
                        "action_score_p10_0_100",
                        "mean_vx_body_mps", "max_sustained_forward_2s_mps",
                        "cot_abs", "cot_positive", "cot_signed",
                        "finish_cot_abs", "finish_cot_signed",
                        "finish_100m_s", "time_to_80pct_command_s",
                        "max_command_overspeed_mps")
        },
    }
    action_summaries = [r.get("action_quality") or {} for r in completed]
    scored_actions = sum(int(a.get("n_scored", 0)) for a in action_summaries)
    unobserved_actions = sum(int(a.get("n_unobserved", 0)) for a in action_summaries)
    invalid_actions = sum(int(a.get("n_invalid", 0)) for a in action_summaries)
    grade_counts = {
        grade: sum(int((a.get("grade_counts") or {}).get(grade, 0))
                   for a in action_summaries)
        for grade in ("good", "watch", "poor")
    }
    mean_action_score = (
        sum(float(a.get("mean_score_0_100")) * int(a.get("n_scored", 0))
            for a in action_summaries if a.get("mean_score_0_100") is not None)
        / scored_actions if scored_actions else None
    )
    component_means = {}
    for component in ("tracking", "stability", "smoothness", "actuator_headroom"):
        component_n = sum(
            int(a.get("n_scored", 0)) for a in action_summaries
            if (a.get("component_mean_0_100") or {}).get(component) is not None
        )
        component_means[component] = (
            sum(float(a["component_mean_0_100"][component]) * int(a["n_scored"])
                for a in action_summaries
                if (a.get("component_mean_0_100") or {}).get(component) is not None)
            / component_n if component_n else None
        )
    action_template = next((a for a in action_summaries if a), {})
    metrics["action_quality"] = {
        "name": action_template.get("name", "Policy action outcome diagnostic (0-100)"),
        "formula": action_template.get("formula", "safety_gate * weighted component mean"),
        "weights": action_template.get("weights", {}),
        "n_scored": scored_actions,
        "n_unobserved": unobserved_actions,
        "n_invalid": invalid_actions,
        "mean_score_0_100": mean_action_score,
        "grade_counts": grade_counts,
        "component_mean_0_100": component_means,
        "grades": action_template.get("grades", {"good_min": 80.0, "watch_min": 60.0}),
        "interpretation": action_template.get("interpretation", "Transition diagnostic, not causal action attribution."),
    }
    mission_failure_counts = Counter()
    safety_failure_counts = Counter()
    for row in rows:
        mission_failure_counts.update(row.get("mission_failure_reasons") or [])
        safety_failure_counts.update(row.get("failure_reasons") or [])
    metrics["mission_failure_reason_counts"] = dict(sorted(mission_failure_counts.items()))
    metrics["safety_failure_reason_counts"] = dict(sorted(safety_failure_counts.items()))
    attempted = len(rows)
    passed = sum(r.get("mission_success") is True for r in rows)
    safe = sum(r.get("safety_pass") is True for r in rows)
    metrics.update(mission_success_rate=passed / attempted if attempted else None,
                   mission_success_95ci=_wilson_interval(passed, attempted),
                   safety_pass_rate=safe / attempted if attempted else None)
    gate_threshold = float(manifest.get("terrain_gate_min_pass_rate", 0.90))
    expected_families = manifest.get("expected_terrain_trials", {})
    family_names = sorted(set(expected_families) | {
        r.get("terrain_family") for r in rows if r.get("terrain_family")
    })
    metrics["terrain_gate_min_pass_rate"] = gate_threshold
    metrics["terrain_families"] = {}
    for family in family_names:
        group = [r for r in rows if r.get("terrain_family") == family]
        expected_n = int(expected_families.get(family, len(group)))
        successes = sum(r.get("terrain_gate_pass") is True for r in group)
        rate = successes / expected_n if expected_n else None
        complete = len(group) >= expected_n
        metrics["terrain_families"][family] = {
            "n": len(group), "expected_n": expected_n,
            "gate_pass_count": successes, "gate_pass_rate": rate,
            "gate_pass_95ci": _wilson_interval(successes, expected_n),
            "gate_threshold": gate_threshold,
            "gate_status": ("pending" if not complete else
                            ("pass" if rate is not None and rate >= gate_threshold else "fail")),
        }
    categories = sorted({r.get("category", "legacy") for r in rows})
    metrics["categories"] = {}
    for category in categories:
        group = [r for r in rows if r.get("category", "legacy") == category]
        metrics["categories"][category] = {
            "n": len(group),
            "success_rate": sum(r.get("mission_success") is True for r in group) / len(group) if group else None,
            "sustained_forward_2s_mps": _statistics([r.get("max_sustained_forward_2s_mps") for r in group]),
            "cot_abs": _statistics([r.get("cot_abs") for r in group]),
        }
    json_write(out / "metrics.json", metrics)
    def fmt(value, digits=3):
        return "n/a" if value is None else f"{float(value):.{digits}f}"

    lines = [f"# Backtest: {manifest['run_id']}", "",
             f"- Mode: **{manifest['mode']}**",
             f"- Started: {manifest['started_at_utc']}",
             f"- Cases: {len(completed)}/{total_cases} completed; "
             f"{metrics['cases_failed']} failed",
             f"- Safety fall triggers (pitch or roll >70°): {metrics['fall_count']} / {len(completed)} completed"
             + (f" ({metrics['fall_rate']:.1%}; 95% CI "
                f"{metrics['fall_rate_95ci'][0]:.1%}–{metrics['fall_rate_95ci'][1]:.1%})"
                if completed else " (n/a)"), "",
             f"- Commands outside deploy.yaml bounds: {metrics['command_envelope_status_counts'].get('outside_deploy_range', 0)}; unknown bounds: {metrics['command_envelope_status_counts'].get('unknown', 0)}. These trials are retained and marked in `summary.csv`.", "",
             "## Mission results", "",
             f"- Mission successes: {passed}/{attempted} attempted (execution errors count as failures)",
             f"- Instrumented safety passes: {safe}/{attempted}",
             "- This suite reports measurements and pass/fail outcomes. Use "
             "`scripts/scorecard_dhav1w.py` for the single aggregate policy score.", "",
             "## Per-action judgement", "",
             f"- Scored policy transitions: {metrics['action_quality']['n_scored']}; "
             f"unobserved final actions: {metrics['action_quality']['n_unobserved']}; "
             f"invalid-state rows: {metrics['action_quality']['n_invalid']}.",
             f"- Mean action outcome score: {fmt(metrics['action_quality']['mean_score_0_100'])}/100.",
             f"- Grades: GOOD {metrics['action_quality']['grade_counts']['good']}, "
             f"WATCH {metrics['action_quality']['grade_counts']['watch']}, "
             f"POOR {metrics['action_quality']['grade_counts']['poor']}.",
             "- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.",
             f"- Formula: `{metrics['action_quality']['formula']}`. The component weights are "
             f"`{json.dumps(metrics['action_quality']['weights'], sort_keys=True)}`; scores use a hard "
             "safety gate for observed absolute roll or pitch >70° or modeled self-contact.",
             "- These action-level values are diagnostics only; they do not contribute a second policy score.",
             "- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.",
             "- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; "
             "the final action is marked `UNOBSERVED` because no subsequent tick exists.", "",
             "| Action component | Mean score | Weight |",
             "|---|---:|---:|"]
    aq_components = metrics["action_quality"].get("component_mean_0_100", {})
    for key, label in (("tracking", "Command tracking"),
                       ("stability", "Body stability"),
                       ("smoothness", "Action smoothness"),
                       ("actuator_headroom", "Actuator headroom")):
        lines.append(f"| {label} | {fmt(aq_components.get(key))} | "
                     f"{fmt(metrics['action_quality']['weights'].get(key))} |")
    lines += ["", "## Category measurements", "",
             "| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |",
             "|---:|---:|---:|---:|---:|"]
    for category, result in metrics["categories"].items():
        success_rate = fmt(result["success_rate"] * 100, 1) + "%" if result["success_rate"] is not None else "n/a"
        speed_mean = (result["sustained_forward_2s_mps"].get("mean")
                      if result["sustained_forward_2s_mps"] else None)
        cot_mean = result["cot_abs"].get("mean") if result["cot_abs"] else None
        lines.append(f"| {category} | {result['n']} | {success_rate} | "
                     f"{fmt(speed_mean)} m/s | {fmt(cot_mean)} |")
    lines += ["", "## Terrain-family gates", "",
              f"Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; "
              f"family threshold: {gate_threshold:.0%}.", "",
              "| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |",
              "|---|---|---:|---:|---:|"]
    for family, result in metrics["terrain_families"].items():
        ci = result["gate_pass_95ci"]
        ci_text = f"{ci[0]:.1%}–{ci[1]:.1%}" if ci else "n/a"
        rate_text = f"{result['gate_pass_rate']:.1%}" if result["gate_pass_rate"] is not None else "n/a"
        lines.append(f"| {family} | {result['gate_status']} | {result['gate_pass_count']} / "
                     f"{result['expected_n']} | {rate_text} | {ci_text} |")
    lines += ["", "## Failure reason counts", "",
              "| Mission failure reason | Cases |",
              "|---|---:|"]
    if mission_failure_counts:
        lines.extend(f"| {reason} | {count} |" for reason, count in sorted(mission_failure_counts.items()))
    else:
        lines.append("| None | 0 |")
    lines += ["", "| Safety failure reason | Cases |", "|---|---:|"]
    if safety_failure_counts:
        lines.extend(f"| {reason} | {count} |" for reason, count in sorted(safety_failure_counts.items()))
    else:
        lines.append("| None | 0 |")
    lines += ["", "## Cases", "",
             "| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in rows:
        lines.append(
            f"| `{row['case_id']}` | {row['status']} | {row['seed']} | "
            f"{row.get('safety_pass')} | {row.get('mission_success')} | "
            f"{fmt(row.get('action_score_mean_0_100'))} | "
            f"{fmt(row.get('action_score_p10_0_100'))} | {fmt(row.get('cot_signed'))} | "
            f"{fmt(row.get('cot_abs'))} | "
            f"{fmt(row['vx_err_rms'])} |"
        )
    lines += ["", "## Aggregate statistics", "",
              "Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.", "",
              "| Metric | N | Mean | Median | p05 | p95 | Min | Max |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name, stats in metrics["statistics"].items():
        if stats:
            lines.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
                name, stats["n"], *(f"{stats[k]:.4g}" for k in
                                    ("mean", "median", "p05", "p95", "min", "max"))))
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _build_driver_command(args, case: dict, case_dir: Path, model: Path,
                          policy: Path, deploy_cfg: Path | None,
                          noise_path: Path | None) -> list[str]:
    scenario = case["scenario"]
    cmd_vel = scenario.get("cmd_vel", [0.5, 0.0, 0.0])
    driver_python = sys.executable
    # MuJoCo's passive viewer needs Cocoa-compatible interpreter startup on
    # macOS. Offscreen video rendering uses MuJoCo's CGL context and can run
    # under the regular Python interpreter.
    if sys.platform == "darwin" and args.viewer:
        mjpython = Path(sys.executable).with_name("mjpython")
        if not mjpython.is_file() or not os.access(mjpython, os.X_OK):
            raise ValueError(
                "MuJoCo visual output on macOS requires mjpython beside the "
                f"active Python interpreter; expected {mjpython}. Reinstall "
                "the mujoco package in this environment."
            )
        driver_python = str(mjpython)
    command = [
        driver_python, str(DRIVER), "--model", str(model), "--policy", str(policy),
        "--duration", str(float(scenario.get("duration_s", 6.0))),
        "--cmd-vel", *[str(float(v)) for v in cmd_vel],
        "--actuator-model", str(scenario.get("actuator_model", args.actuator_model)),
        "--leg-motor-law", str(scenario.get("leg_motor_law", args.leg_motor_law)),
        "--leg-braking-law", str(scenario.get("leg_braking_law", args.leg_braking_law)),
        "--actuator-scale", str(float(scenario.get("actuator_scale", 1.0))),
        "--overspeed-torque", str(scenario.get("overspeed_torque", args.overspeed_torque)),
        "--wheel-loss-scale", str(float(scenario.get("wheel_loss_scale", args.wheel_loss_scale))),
        "--motor-noise-std", str(float(args.motor_noise_std)),
        "--motor-noise-correlation-s", str(float(args.motor_noise_correlation_s)),
        "--friction-scale", str(float(scenario.get("friction_scale", 1.0))),
        "--impratio", str(float(scenario.get("impratio", args.impratio))),
        "--payload-kg", str(float(scenario.get("payload_kg", 0.0))),
        "--payload-com-z", str(float(scenario.get("payload_com_z", 0.10))),
        "--payload-com-x", str(float(scenario.get("payload_com_x", 0.0))),
        "--payload-com-y", str(float(scenario.get("payload_com_y", 0.0))),
        "--seed", str(case["seed"]),
        "--spawn-x", str(float(scenario.get("spawn_x", 0.0))),
        "--spawn-y", str(float(scenario.get("spawn_y", 0.0))),
        "--spawn-yaw", str(float(scenario.get("spawn_yaw", 0.0))),
        "--scenario-json", json.dumps(case, sort_keys=True, separators=(",", ":")),
        "--replay-out", str(case_dir / "streams" / "policy.csv"),
        "--analyze", "--analyze-dir", str(case_dir / "analysis"),
        "--analyze-decim", str(args.analyze_decim), "--plot-format",
        "both" if args.plots else "none",
    ]
    if "cmd_pose" in scenario:
        command.extend(["--cmd-pose", *[str(float(v)) for v in scenario["cmd_pose"]]])
    for key, flag in (("spawn_z", "--spawn-z"),
                      ("spawn_surface_z", "--spawn-surface-z")):
        if scenario.get(key) is not None:
            command.extend([flag, str(float(scenario[key]))])
    sim_timestep = scenario.get("sim_timestep")
    if sim_timestep is not None:
        command.extend(["--sim-timestep", str(float(sim_timestep))])
    command.extend([
        "--integrator", str(scenario.get("integrator", "mjcf")),
        "--solver", str(scenario.get("solver", "mjcf")),
        *(["--solver-iterations", str(int(args.solver_iterations))] if args.solver_iterations else []),
        *(["--ls-iterations", str(int(args.ls_iterations))] if args.ls_iterations else []),
        "--rolling-scale", str(float(scenario.get("rolling_scale", 1.0))),
        "--soil-scale", str(float(scenario.get("soil_scale", 1.0))),
        "--action-delay-s", str(float(scenario.get("action_delay_s", 0.0))),
        "--wheel-action-delay-s", str(float(scenario.get("wheel_action_delay_s", 0.0))),
        "--obs-delay-s", str(float(scenario.get("obs_delay_s", 0.0))),
        "--attitude-estimator", str(scenario.get("attitude_estimator", "truth")),
        "--mahony-kp", str(float(args.mahony_kp)),
        "--mahony-ki", str(float(args.mahony_ki)),
        "--accel-noise-std", str(float(args.accel_noise_std)),
    ])
    for key, flag in (("push_force_n", "--push-force-n"),
                      ("push_start_s", "--push-start-s"),
                      ("push_dur_s", "--push-dur-s"),
                      ("push_vel_mps", "--push-vel-mps"),
                      ("push_vel_start_s", "--push-vel-start-s")):
        if scenario.get(key) is not None:
            command.extend([flag, str(float(scenario[key]))])
    for key, flag in (("push_dir", "--push-dir"),
                      ("push_vel_dir", "--push-vel-dir")):
        if key in scenario:
            command.extend([flag, *[str(float(v)) for v in scenario[key]]])
    if scenario.get("hw_strict", args.hw_strict):
        command.append("--hw-strict")
    if deploy_cfg:
        command.extend(["--deploy-cfg", str(deploy_cfg)])
    if noise_path:
        command.extend(["--sensor-noise-json", str(noise_path)])
    if args.recompute_rewards:
        command.append("--analyze-rewards")
    else:
        command.append("--no-analyze-rewards")
    if args.viewer:
        command.append("--viewer")
    if args.video:
        command.extend(["--video-out", str(case_dir / "media" / "rollout.mp4")])
    return command


def _load_previous(out: Path, expected: dict, resume: bool) -> dict[str, dict]:
    manifest_path = out / "manifest.json"
    if not manifest_path.exists():
        if resume and any(out.iterdir()):
            raise ValueError("--resume requested, but output folder has no manifest.json")
        return {}
    if not resume:
        raise FileExistsError(f"output folder already exists: {out} (use --resume to continue)")
    current = json.loads(manifest_path.read_text(encoding="utf-8"))
    for key in ("policy_sha256", "deploy_cfg_sha256", "model_sha256s",
                "suite_sha256", "mode", "base_seed", "expected_case_ids",
                "expected_terrain_trials", "terrain_gate_min_pass_rate",
                "source_sha256s", "asset_sha256s", "execution_options"):
        if current.get(key) != expected.get(key):
            raise ValueError(f"cannot resume: manifest field {key!r} differs")
    previous = {}
    for path in (out / "cases").glob("*/case_summary.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("status") == "completed":
            previous[data["case_id"]] = data
    return previous


def run(args) -> int:
    if args.workers is None:
        args.workers = max(1, (os.cpu_count() or 2) // 2)
    if args.workers < 1:
        raise ValueError("--workers must be at least 1")
    if args.analyze_decim < 1 or (args.case_timeout is not None and (not math.isfinite(args.case_timeout) or args.case_timeout <= 0)):
        raise ValueError("analyze-decim and case-timeout must be positive")
    physics = resolve_physics(args)
    for name in ("action_delay_s", "wheel_action_delay_s", "obs_delay_s"):
        value = getattr(args, name)
        if not math.isfinite(value) or not 0 <= value <= 0.5:
            raise ValueError(f"{name.replace('_', '-')} must be within [0, 0.5] s")
    for name in ("mahony_kp", "mahony_ki", "accel_noise_std"):
        if not math.isfinite(getattr(args, name)) or getattr(args, name) < 0:
            raise ValueError(f"{name.replace('_', '-')} must be finite and non-negative")
    global_sensor_noise = None
    if args.sensor_noise_json:
        global_sensor_noise = json.loads(resolve_path(args.sensor_noise_json).read_text(encoding="utf-8"))
        ObservationNoiseModel(global_sensor_noise)  # validate before any case runs
    if not math.isfinite(args.wheel_loss_scale) or args.wheel_loss_scale <= 0:
        raise ValueError("wheel-loss-scale must be positive and finite")
    if not math.isfinite(args.motor_noise_std) or not 0 <= args.motor_noise_std <= 1:
        raise ValueError("motor-noise-std must be between 0 and 1")
    if (not math.isfinite(args.motor_noise_correlation_s) or
            (args.motor_noise_std > 0 and args.motor_noise_correlation_s <= 0)):
        raise ValueError("motor-noise-correlation-s must be positive when motor noise is enabled")
    suite_path = resolve_path(args.suite)
    suite = load_suite(suite_path)
    policy = resolve_path(args.policy)
    if not policy.is_file():
        raise FileNotFoundError(f"policy checkpoint not found: {policy}")
    if args.video:
        import mujoco
        try:
            preflight_model = mujoco.MjModel.from_xml_string("<mujoco/>")
            with mujoco.Renderer(preflight_model, width=64, height=64):
                pass
        except Exception as exc:
            raise ValueError(f"video renderer unavailable before batch start: {exc}; on macOS run from a logged-in desktop Terminal") from exc
    global_model = resolve_path(args.model) if args.model else None
    if args.deploy_cfg:
        deploy_cfg = resolve_path(args.deploy_cfg)
    else:
        deploy_candidates = [
            policy.parent / "deploy.yaml",
            policy.parent / "params" / "deploy.yaml",
            policy.parent.parent / "params" / "deploy.yaml",
        ]
        deploy_cfg = next((p.resolve() for p in deploy_candidates if p.is_file()), None)
    if deploy_cfg and not deploy_cfg.is_file():
        raise FileNotFoundError(f"deployment config not found: {deploy_cfg}")
    policy_dt_s = 0.02
    deploy_data = {}
    if deploy_cfg:
        import yaml
        deploy_data = yaml.safe_load(deploy_cfg.read_text(encoding="utf-8")) or {}
        policy_dt_s = float(deploy_data.get("policy_dt", policy_dt_s))
    if not DRIVER.is_file():
        raise FileNotFoundError(f"sim2sim driver not found: {DRIVER}")

    default_trials = {"nominal": 1, "robustness": 10, "stress": 8}[args.mode]
    trials = args.trials if args.trials is not None else default_trials
    if trials < 1:
        raise ValueError("--trials must be at least 1")
    cases = []
    case_index = 0
    timestep_cache = {}
    for source in suite["scenarios"]:
        model_value = source.get("model") or (str(global_model) if global_model else None)
        if not model_value:
            raise ValueError(f"scenario {source['id']!r} needs a model path or pass --model")
        model = resolve_path(model_value)
        if not model.is_file():
            raise FileNotFoundError(f"MJCF model not found: {model}")
        if model not in timestep_cache:
            import mujoco
            timestep_cache[model] = float(mujoco.MjModel.from_xml_path(str(model)).opt.timestep)
        count = trials
        if args.mode != "nominal" and not source.get("randomize"):
            raise ValueError(f"scenario {source['id']!r} needs a 'randomize' block for {args.mode} mode")
        for trial in range(count):
            seed = stable_seed(args.seed, source["id"], trial)
            realized, random_meta = realize_scenario(source, args.mode, trial, seed)
            realized["model"] = str(model)
            realized.setdefault("cmd_vel", [0.5, 0.0, 0.0])
            realized.setdefault("duration_s", 6.0)
            realized.setdefault("payload_kg", 0.0)
            realized.setdefault("payload_com_z", 0.10)
            realized.setdefault("friction_scale", 1.0)
            realized.setdefault("actuator_scale", 1.0)
            realized.setdefault("spawn_x", 0.0)
            realized.setdefault("spawn_y", 0.0)
            realized.setdefault("spawn_yaw", 0.0)
            realized.setdefault("spawn_z", None)
            realized.setdefault("spawn_surface_z", 0.0)
            if physics["forced"]:
                # A preset wins over the suite's own solver fields (every arena
                # level pins sim_timestep 0.005); keep what the suite asked for.
                for key in ("sim_timestep", "impratio", "integrator", "solver"):
                    if key in source and source[key] != physics[key]:
                        realized[f"suite_{key}"] = source[key]
                    realized[key] = physics[key]
            else:
                realized.setdefault("sim_timestep", physics["sim_timestep"])
                realized.setdefault("impratio", physics["impratio"])
                realized.setdefault("integrator", physics["integrator"])
                realized.setdefault("solver", physics["solver"])
            realized["physics_preset"] = args.physics
            for key in DELAY_FIELDS:
                realized.setdefault(key, float(getattr(args, key)))
            realized.setdefault("attitude_estimator", args.attitude_estimator)
            realized.setdefault("rolling_scale", float(args.rolling_scale))
            realized.setdefault("soil_scale", float(args.soil_scale))
            realized.setdefault("fall_rule", args.fall_rule)
            if global_sensor_noise is not None:
                # The global sensor model is the base; a scenario's own sensor
                # randomization overrides it channel by channel.
                merged = {"seed": int(seed), "channels": {
                    **global_sensor_noise.get("channels", {}),
                    **((random_meta or {}).get("sensor_noise") or {}).get("channels", {})}}
                random_meta = {**(random_meta or {}), "sensor_noise": merged}
            realized["physics_timestep_s"] = float(
                realized["sim_timestep"] or timestep_cache[model])
            realized["policy_dt_s"] = policy_dt_s
            realized.setdefault("push_force_n", None)
            realized.setdefault("push_vel_mps", None)
            realized.setdefault("push_dir", [1.0, 0.0, 0.0])
            realized.setdefault("push_start_s", 2.0)
            realized.setdefault("push_dur_s", 0.1)
            realized.setdefault("push_vel_dir", [0.0, 1.0, 0.0])
            realized.setdefault("push_vel_start_s", 3.0)
            if "actuator_model" not in realized:
                realized["actuator_model"] = args.actuator_model
            realized.setdefault("overspeed_torque", args.overspeed_torque)
            realized.setdefault("wheel_loss_scale", args.wheel_loss_scale)
            realized.setdefault("hw_strict", args.hw_strict)
            case_id = f"{case_index + 1:04d}_{slug(str(source['id']))}_t{trial + 1:03d}"
            case = {
                "case_id": case_id, "scenario_id": str(source["id"]),
                "mode": args.mode, "trial": trial + 1, "seed": seed,
                "scenario": realized, "randomization": random_meta,
                "randomization_ranges": source.get("randomize", {}),
                "command_envelope_status": _command_envelope_status(realized, deploy_data),
                "command_envelope_bounds": deploy_data.get("twist_command"),
            }
            cases.append(case)
            case_index += 1

    # Hash the normalized suite that is archived for this run. In particular,
    # retired score fields are removed by load_suite and do not affect the
    # scenario identity or paired comparisons.
    suite_bytes = (json.dumps(clean_json(suite), indent=2, sort_keys=True,
                               allow_nan=False) + "\n").encode("utf-8")
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = resolve_path(args.out) if args.out else ROOT / "results" / "backtester" / run_id
    source_files = [*sorted((ROOT / "backtester").glob("*.py")),
                    *sorted((ROOT / "scripts").glob("_*.py")), DRIVER]
    used_scenes = {case["scenario"]["model"] for case in cases}
    asset_files = []
    for path in sorted((ROOT / "xterra_loco/mjlab/assets/dhav1w").rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        if path.name.startswith("scene_") and str(path.resolve()) not in used_scenes:
            continue
        asset_files.append(path)
    expected = {
        "policy_sha256": sha256(policy), "suite_sha256": hashlib.sha256(suite_bytes).hexdigest(),
        "deploy_cfg_sha256": sha256(deploy_cfg) if deploy_cfg else None,
        "model_sha256s": {case["scenario"]["model"]: sha256(Path(case["scenario"]["model"]))
                           for case in cases},
        "mode": args.mode, "base_seed": int(args.seed),
        "expected_case_ids": [case["case_id"] for case in cases],
        "expected_terrain_trials": dict(Counter(
            case["scenario"].get("terrain_family") for case in cases
            if case["scenario"].get("terrain_family")
        )),
        "terrain_gate_min_pass_rate": suite["terrain_gate_min_pass_rate"],
        "source_sha256s": {str(p.relative_to(ROOT)): sha256(p) for p in source_files},
        "asset_sha256s": {str(p.relative_to(ROOT)): sha256(p) for p in asset_files},
        "execution_options": {"video": args.video, "plots": args.plots,
                              "physics": args.physics,
                              "sim_timestep": physics["sim_timestep"],
                              "impratio": physics["impratio"],
                              "integrator": physics["integrator"],
                              "solver": physics["solver"],
                              "solver_iterations": args.solver_iterations,
                              "ls_iterations": args.ls_iterations,
                              "physics_forced": physics["forced"],
                              "action_delay_s": args.action_delay_s,
                              "wheel_action_delay_s": args.wheel_action_delay_s,
                              "obs_delay_s": args.obs_delay_s,
                              "attitude_estimator": args.attitude_estimator,
                              "mahony_kp": args.mahony_kp, "mahony_ki": args.mahony_ki,
                              "accel_noise_std": args.accel_noise_std,
                              "fall_rule": args.fall_rule,
                              "rolling_scale": args.rolling_scale,
                              "soil_scale": args.soil_scale,
                              "sensor_noise_json_sha256": (sha256(resolve_path(args.sensor_noise_json))
                                                           if args.sensor_noise_json else None),
                              "analyze_decim": args.analyze_decim,
                              "actuator_model": args.actuator_model,
                              "leg_motor_law": args.leg_motor_law,
                              "leg_braking_law": args.leg_braking_law,
                              "hw_strict": args.hw_strict,
                              "overspeed_torque": args.overspeed_torque,
                              "wheel_loss_scale": args.wheel_loss_scale,
                              "motor_noise_std": args.motor_noise_std,
                              "motor_noise_correlation_s": args.motor_noise_correlation_s,
                              "case_timeout_s": args.case_timeout},
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        previous = _load_previous(out, expected, args.resume)
    else:
        if args.resume:
            raise FileNotFoundError(f"cannot resume missing output folder: {out}")
        out.mkdir(parents=True)
        previous = {}

    if not (out / "scenario_suite.json").exists():
        json_write(out / "scenario_suite.json", suite)
    try:
        import mujoco
        mujoco_version = mujoco.__version__
    except Exception:
        mujoco_version = package_version("mujoco")
    manifest_path = out / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = {
            **expected, "schema_version": 2, "seed_scheme": "sha256(base_seed:scenario_id:trial)", "run_id": run_id,
            "started_at_utc": utc_now(), "status": "running",
            "policy_path": str(policy), "deploy_cfg_path": str(deploy_cfg) if deploy_cfg else None,
            "suite_path": str(suite_path), "suite_name": suite.get("name", suite_path.stem),
            "code_revision": git_revision(), "platform": platform.platform(),
            "git_worktree_dirty": git_worktree_dirty(),
            "python": sys.version.split()[0],
            "packages": {name: package_version(name) for name in
                         ("mujoco", "mujoco-warp", "warp-lang", "mjlab", "torch", "numpy")},
            "mujoco_runtime_version": mujoco_version,
            "policy_sha256": sha256(policy),
            "deploy_cfg_sha256": expected["deploy_cfg_sha256"],
            "model_sha256s": expected["model_sha256s"],
            "suite_sha256": expected["suite_sha256"],
            "mode": args.mode, "base_seed": int(args.seed),
            "actuator_model": args.actuator_model,
            "hw_strict": args.hw_strict, "overspeed_torque": args.overspeed_torque,
            "wheel_loss_scale": args.wheel_loss_scale,
            "motor_noise": {"std_fraction_of_torque_capacity": args.motor_noise_std,
                            "correlation_s": args.motor_noise_correlation_s},
            "policy_dt_s": policy_dt_s,
            "logging": {"policy_replay": True, "physics_analytics": True,
                        "analyze_decim": args.analyze_decim,
                        "motor_noise_std": args.motor_noise_std,
                        "motor_noise_correlation_s": args.motor_noise_correlation_s,
                        "plots": args.plots, "video": args.video},
            "expected_case_ids": expected["expected_case_ids"],
            "expected_terrain_trials": expected["expected_terrain_trials"],
            "terrain_gate_min_pass_rate": expected["terrain_gate_min_pass_rate"],
            "cases_completed": [],
        }
        json_write(manifest_path, manifest)

    rows = list(previous.values())
    _write_summary_csv(out, rows)
    _write_aggregate(out, manifest, rows)
    cases_root = out / "cases"
    cases_root.mkdir(parents=True, exist_ok=True)

    def prepare(case):
        case_dir = cases_root / case["case_id"]
        if case_dir.exists() and any(case_dir.iterdir()):
            archive = out / "attempts" / f"{case['case_id']}_{time.time_ns()}"
            archive.parent.mkdir(exist_ok=True)
            shutil.move(str(case_dir), str(archive))
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir / "streams").mkdir(exist_ok=True)
        (case_dir / "logs").mkdir(exist_ok=True)
        model = Path(case["scenario"]["model"])
        noise_config = (case["randomization"] or {}).get("sensor_noise")
        noise_path = None
        if noise_config:
            noise_path = case_dir / "sensor_noise.json"
            json_write(noise_path, noise_config)
        json_write(case_dir / "scenario.json", case)
        append_jsonl(case_dir / "events.jsonl", {
            "event_type": "case_started", "severity": "info",
            "timestamp_utc": utc_now(), "case_id": case["case_id"],
            "scenario_id": case["scenario_id"], "seed": case["seed"],
        })
        command = _build_driver_command(args, case, case_dir, model, policy,
                                        deploy_cfg, noise_path)
        json_write(case_dir / "command.json", {"argv": command, "cwd": str(ROOT)})
        print(f"[backtester] {case['case_id']} mode={case['mode']} seed={case['seed']}",
              flush=True)
        return case_dir, command

    def finish(case, case_dir, return_code, error):
        metrics_path = case_dir / "analysis" / "metrics.json"
        metrics = None
        if metrics_path.is_file():
            try:
                metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                error = error or f"could not read metrics.json: {exc}"
        elif return_code == 0:
            error = "sim2sim exited successfully but did not write analysis/metrics.json"
        mission_path = case_dir / "analysis" / "mission_metrics.json"
        mission = {}
        if mission_path.is_file():
            try:
                mission = json.loads(mission_path.read_text())
            except (OSError, json.JSONDecodeError) as exc:
                error = error or f"could not read mission metrics: {exc}"
        if return_code == 0 and not mission:
            error = error or "sim2sim did not write mission metrics"
        status = "completed" if return_code == 0 and metrics is not None and mission and error is None else "failed"
        summary = _case_summary(case, status, return_code, metrics, error)
        summary["category"] = case["scenario"].get("category", "legacy")
        summary.update({key: mission.get(key) for key in SUMMARY_FIELDS if key in mission})
        summary.update({key: value for key, value in (mission.get("realism") or {}).items()
                        if key in SUMMARY_FIELDS})
        summary["mission_success"] = status == "completed" and mission.get("mission_success") is True
        summary["safety_pass"] = status == "completed" and mission.get("safety_pass") is True
        summary["terrain_gate_pass"] = bool(
            status == "completed" and summary.get("mission_success") and
            summary.get("safety_pass") and mission.get("coverage_pass", True)
        )
        action_quality = (metrics or {}).get("action_quality") or {}
        summary["action_quality"] = action_quality
        summary["action_score_mean_0_100"] = action_quality.get("mean_score_0_100")
        summary["action_score_p10_0_100"] = action_quality.get("p10_score_0_100")
        summary["action_scores_n"] = action_quality.get("n_scored", 0)
        grade_counts = action_quality.get("grade_counts") or {}
        action_n = int(action_quality.get("n_scored", 0))
        summary["action_good_fraction"] = grade_counts.get("good", 0) / action_n if action_n else None
        summary["action_watch_fraction"] = grade_counts.get("watch", 0) / action_n if action_n else None
        summary["action_poor_fraction"] = grade_counts.get("poor", 0) / action_n if action_n else None
        json_write(case_dir / "case_summary.json", {**summary, "metrics": metrics, "mission_metrics": mission})
        if summary.get("fell") is True:
            append_jsonl(case_dir / "events.jsonl", {
                "event_type": "fall_detected", "severity": "error",
                "timestamp_utc": utc_now(), "sim_time_s": summary.get("fell_at_s"),
                "case_id": case["case_id"], "scenario_id": case["scenario_id"],
                "evidence": "analysis/mission_metrics.json#/fell_at_s",
            })
        append_jsonl(case_dir / "events.jsonl", {
            "event_type": "case_completed" if status == "completed" else "case_failed",
            "severity": "info" if status == "completed" else "error",
            "timestamp_utc": utc_now(), "case_id": case["case_id"],
            "return_code": return_code, "error": error,
        })
        append_jsonl(out / "events.jsonl", {
            "event_type": "case_completed" if status == "completed" else "case_failed",
            "severity": "info" if status == "completed" else "error",
            "timestamp_utc": utc_now(), "case_id": case["case_id"],
            "scenario_id": case["scenario_id"], "seed": case["seed"],
            "status": status, "return_code": return_code, "error": error,
        })
        rows.append(summary)
        # Keep rows in case order whatever order parallel workers finish in.
        rows.sort(key=lambda r: r["case_id"])
        _write_summary_csv(out, rows)
        _write_aggregate(out, manifest, rows)
        manifest["cases_completed"] = [r["case_id"] for r in rows if r["status"] == "completed"]
        manifest["cases_failed"] = [r["case_id"] for r in rows if r["status"] == "failed"]
        manifest["status"] = "running" if len(rows) < len(cases) else (
            "completed" if all(r["status"] == "completed" for r in rows) else "completed_with_errors")
        manifest["updated_at_utc"] = utc_now()
        json_write(manifest_path, manifest)

    def stop_child(child):
        if child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()

    child_env = None
    args.workers = min(args.workers, max(1, sum(1 for c in cases if c["case_id"] not in previous)))
    if args.workers > 1:
        # One math thread per driver: N processes on N cores beat N processes
        # each spawning a full torch / BLAS thread pool.
        child_env = {**os.environ, "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
                     "OPENBLAS_NUM_THREADS": "1"}
    pending = [case for case in cases if case["case_id"] not in previous]
    for case in cases:
        if case["case_id"] in previous:
            print(f"[backtester] skip completed {case['case_id']}", flush=True)
    running = []   # (case, case_dir, child, log_handle, started, timeout, last_note)
    try:
        while pending or running:
            while pending and len(running) < args.workers:
                case = pending.pop(0)
                case_dir, command = prepare(case)
                log = (case_dir / "logs" / "console.log").open("w", encoding="utf-8")
                timeout = args.case_timeout or max(120, float(case["scenario"]["duration_s"]) * 15)
                try:
                    child = subprocess.Popen(command, cwd=ROOT, stdout=log, env=child_env,
                                             stderr=subprocess.STDOUT, start_new_session=True)
                except OSError as exc:
                    log.close()
                    finish(case, case_dir, None, f"failed to start sim2sim: {exc}")
                    continue
                now = time.monotonic()
                running.append([case, case_dir, child, log, now, timeout, now])
            time.sleep(0.05 if args.workers > 1 else 0.01)
            for item in list(running):
                case, case_dir, child, log, started, timeout, last_note = item
                return_code = child.poll()
                elapsed = time.monotonic() - started
                if return_code is None and elapsed > timeout:
                    stop_child(child)
                    log.close()
                    running.remove(item)
                    finish(case, case_dir, -9, "scenario exceeded its wall-clock timeout")
                    continue
                if return_code is None:
                    if time.monotonic() - last_note >= 15:
                        print(f"[backtester] {case['case_id']} running, wall={elapsed:.0f}s", flush=True)
                        item[6] = time.monotonic()
                    continue
                log.close()
                running.remove(item)
                finish(case, case_dir, return_code,
                       None if return_code == 0 else f"sim2sim exited with status {return_code}")
    except KeyboardInterrupt:
        for case, case_dir, child, log, *_ in running:
            stop_child(child)
            log.close()
        manifest["status"] = "interrupted"
        manifest["updated_at_utc"] = utc_now()
        json_write(manifest_path, manifest)
        append_jsonl(out / "events.jsonl", {"event_type": "batch_interrupted", "timestamp_utc": utc_now(),
                                            "case_ids": [item[0]["case_id"] for item in running]})
        print(f"[backtester] interrupted; resume matching inputs at {out}", flush=True)
        return 130

    manifest["cases_completed"] = [r["case_id"] for r in rows if r["status"] == "completed"]
    manifest["cases_failed"] = [r["case_id"] for r in rows if r["status"] == "failed"]
    manifest["status"] = "completed" if len(rows) == len(cases) and not manifest["cases_failed"] else (
        "completed_with_errors" if len(rows) == len(cases) else "interrupted")
    manifest["updated_at_utc"] = utc_now()
    json_write(manifest_path, manifest)
    _write_summary_csv(out, rows)
    _write_aggregate(out, manifest, rows)
    print(f"[backtester] output: {out}", flush=True)
    return 0 if manifest["status"] == "completed" else 1


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Run reproducible DHAV-1W MuJoCo backtests.")
    p.add_argument("--policy", required=True, help="Path to a trained .pt checkpoint.")
    p.add_argument("--suite", required=True, help="JSON scenario suite.")
    p.add_argument("--model", help="Default MJCF model; a scenario can override it.")
    p.add_argument("--deploy-cfg", help="Deployment YAML; auto-resolved by sim2sim if omitted.")
    p.add_argument("--mode", choices=("nominal", "robustness", "stress"), default="nominal")
    p.add_argument("--trials", type=int, help="Trials per scenario (defaults: 1 / 10 / 8 by mode).")
    p.add_argument("--seed", type=int, default=42, help="Base seed; paired suite runs reuse it.")
    p.add_argument("--out", help="Output directory; default results/backtester/<UTC run id>.")
    p.add_argument("--resume", action="store_true", help="Resume matching incomplete output directory.")
    p.add_argument("--actuator-model", choices=("auto", "dcmotor", "ideal"), default="auto")
    p.add_argument("--leg-motor-law", choices=("legacy", "measured_p50"), default="legacy")
    p.add_argument("--leg-braking-law", choices=("plateau", "mirrored"), default="plateau")
    p.add_argument("--hw-strict", action="store_true",
                   help="Fail a case on any joint above its measured no-load speed or past its "
                        "range, with stiff joint stops; a scenario's hw_strict overrides it")
    p.add_argument("--overspeed-torque", choices=("brake", "coast", "clamp"), default="brake",
                   help="Torque above no-load speed: brake (training law) or coast (driver drops out)")
    p.add_argument("--wheel-loss-scale", type=float, default=1.0,
                   help="Default scale on wheel damping and frictionloss (grass bracket)")
    p.add_argument("--physics", choices=(*PHYSICS_PRESETS, "scenario"), default="organisers",
                   help="Solver preset applied to EVERY case, overriding suite values: "
                        "organisers (default) = 0.5 ms RK4 impratio 100, as the organisers' "
                        "sim2sim on main runs dhav1w.xml; team = 5 ms RK4 impratio 10 (this "
                        "backtester's old default); training = 5 ms implicitfast impratio 10 "
                        "(mjlab). 'scenario' restores the old rule: a suite's own "
                        "sim_timestep/impratio win, else the flags below / 5 ms / 10.")
    p.add_argument("--sim-timestep", type=float, default=None,
                   help="Override the preset's solver step in seconds")
    p.add_argument("--impratio", type=float, default=None,
                   help="Override the preset's friction cone impedance ratio")
    p.add_argument("--integrator", choices=INTEGRATOR_CHOICES, default=None,
                   help="Override the preset's integrator ('mjcf' keeps the scene's own)")
    p.add_argument("--solver", choices=SOLVER_CHOICES, default=None,
                   help="Override the preset's constraint solver (presets use Newton, MuJoCo's "
                        "default); cg measured ~1.9x faster per step on this robot")
    p.add_argument("--solver-iterations", type=int, default=None,
                   help="Override solver iterations for every case (mjlab training uses 10)")
    p.add_argument("--ls-iterations", type=int, default=None,
                   help="Override line-search iterations for every case (mjlab training uses 20)")
    p.add_argument("--action-delay-s", type=float, default=0.0,
                   help="Leg actuator delay in seconds for every case (training: 0.005-0.020)")
    p.add_argument("--wheel-action-delay-s", type=float, default=0.0,
                   help="Wheel actuator delay in seconds for every case")
    p.add_argument("--obs-delay-s", type=float, default=0.0,
                   help="Age of encoder/gyro/attitude readings the policy sees, seconds")
    p.add_argument("--attitude-estimator", choices=("truth", "mahony"), default="truth",
                   help="Projected gravity from the true orientation or a Mahony IMU filter")
    p.add_argument("--mahony-kp", type=float, default=0.5,
                   help="Mahony accelerometer gain; results are sensitive to it (see README)")
    p.add_argument("--mahony-ki", type=float, default=0.0)
    p.add_argument("--accel-noise-std", type=float, default=0.0,
                   help="Accelerometer white noise for the Mahony filter, m/s^2")
    p.add_argument("--sensor-noise-json",
                   help="Sensor model (std/bias/walk per channel) applied to every case; "
                        "a scenario's own sensor randomization overrides it per channel")
    p.add_argument("--rolling-scale", type=float, default=1.0,
                   help="Default multiplier on terrain rolling resistance (randomizable per scenario)")
    p.add_argument("--soil-scale", type=float, default=1.0,
                   help="Soft-ground scenes: multiply soil stiffness and cohesion (randomizable)")
    p.add_argument("--fall-rule", choices=FALL_RULES, default="roll_pitch",
                   help="What fails a run at 70 degrees: |roll| or |pitch| (problem-statement "
                        "wording, default), total tilt, or either. Both are always reported.")
    p.add_argument("--motor-noise-std", type=float, default=0.01,
                   help="RMS correlated torque disturbance as a fraction of motor capacity; 0 disables")
    p.add_argument("--motor-noise-correlation-s", type=float, default=0.02,
                   help="First-order torque-noise correlation time in seconds")
    p.add_argument("--analyze-decim", type=int, default=1)
    p.add_argument("--case-timeout", type=float, default=None)
    p.add_argument("--workers", type=int, default=None,
                   help="Cases run concurrently. Default: half the logical CPUs (about the "
                        "physical core count), capped at the number of cases. With N > 1 each "
                        "driver gets one math thread; results are identical to --workers 1.")
    p.add_argument("--plots", action="store_true", help="Write per-run plots and PDF (slower).")
    p.add_argument("--video", action="store_true", help="Save a rollout MP4 for every case.")
    p.add_argument("--viewer", action="store_true", help="Show the MuJoCo viewer while each case runs.")
    p.add_argument("--recompute-rewards", action="store_true",
                   help="Recompute training reward terms in each analysis report.")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return run(args)
    except (ValueError, FileNotFoundError, FileExistsError, json.JSONDecodeError) as exc:
        print(f"[backtester] error: {exc}", file=sys.stderr)
        return 2
