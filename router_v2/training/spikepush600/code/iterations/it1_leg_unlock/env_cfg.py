import math
import os

from mjlab.envs import ManagerBasedRlEnvCfg
from mjlab.managers import CurriculumTermCfg, RewardTermCfg
from mjlab.sensor import GridPatternCfg, ObjRef, TerrainHeightSensorCfg

from xterra_loco.mjlab.tasks.velocity.config.dhav1w.phase1_highspeed_env_cfg import (
    dhav1w_phase1_highspeed_env_cfg,
)

from .curriculum import speed_frontier
from .rewards import capped_progress, gated, stride_air_time

SPEED_X_MAX = float(os.environ.get("XT_SPEED_X_MAX", "6.0"))
SPEED_X_START = float(os.environ.get("XT_SPEED_X_START", "3.0"))
GATE_LO, GATE_HI = 2.8, 3.8

GATED_FLOORS = {
    "wheel_air_dwell": 0.0,
    "wheel_contact_cycles": 0.0,
    "soft_landing": 0.2,
    "lin_vel_z": 0.25,
    "ang_vel_xy": 0.5,
    "base_height": 0.2,
    "flat_orientation": 0.5,
    "joint_pos_penalty": 0.2,
    "ground_reaction_force_moving": 0.2,
    "action_rate": 0.5,
    "smoothness": 0.5,
}


def apply_baseline_v2(cfg: ManagerBasedRlEnvCfg) -> None:
    cfg.rewards["track_lin_vel_x"].params["std_max"] = 0.4 * SPEED_X_MAX
    cfg.rewards["track_avg_lin_vel_xy"].params["std_max"] = 0.27 * SPEED_X_MAX
    cfg.rewards["base_height"].params.update(height_sensor_name="base_height_scan", max_error=0.3)
    cfg.rewards["flat_orientation"].params["sensor_names"] = ("terrain_scan",)
    cfg.scene.sensors = (cfg.scene.sensors or ()) + (
        TerrainHeightSensorCfg(
            name="base_height_scan",
            frame=ObjRef(type="body", name="base", entity="robot"),
            pattern=GridPatternCfg(size=(0.4, 0.3), resolution=0.1),
            max_distance=5.0,
            include_geom_groups=(0,),
            ray_alignment="yaw",
            reduction="mean",
        ),
    )
    progress = cfg.rewards["directional_progress"]
    progress.func = capped_progress
    progress.params.update(max_progress_rate=SPEED_X_MAX + 0.5, cmd_rate_margin=0.1)


def apply_speed_terrain(cfg: ManagerBasedRlEnvCfg) -> None:
    generator = cfg.scene.terrain.terrain_generator
    generator.sub_terrains.pop("drop2m", None)
    generator.sub_terrains["flat"].proportion = 0.30
    generator.sub_terrains["random_rough"].proportion = 0.40
    generator.sub_terrains["random_rough"].noise_range = (0.005, 0.10)
    slope = math.tan(math.radians(20.0))
    for name in ("hf_pyramid_slope", "hf_pyramid_slope_inv"):
        generator.sub_terrains[name].proportion = 0.15
        generator.sub_terrains[name].slope_range = (0.0, slope)


def apply_leg_unlock(cfg: ManagerBasedRlEnvCfg) -> None:
    for name, floor in GATED_FLOORS.items():
        term = cfg.rewards[name]
        term.params = {"term": term.func, "floor": floor, "v_lo": GATE_LO, "v_hi": GATE_HI, **term.params}
        term.func = gated
    cfg.rewards["stride_air_time"] = RewardTermCfg(
        func=stride_air_time,
        weight=0.5,
        params={"sensor_name": "wheels_ground_contact", "threshold": 0.1, "max_air": 0.3,
                "v_lo": GATE_LO + 0.2, "v_hi": GATE_HI + 0.2},
    )


def apply_speed_commands(cfg: ManagerBasedRlEnvCfg) -> None:
    twist = cfg.commands["twist"]
    twist.ranges.lin_vel_x = (-2.0, SPEED_X_START)
    twist.resampling_time_range = (10.0, 10.0)
    twist.rel_atcap_envs = float(os.environ.get("XT_ATCAP_FRAC", "0.30"))
    twist.atcap_band_frac = float(os.environ.get("XT_ATCAP_BAND", "0.15"))
    twist.rel_lowspeed_envs = 0.10
    twist.rel_probe_envs = 0.15
    twist.probe_gain = 1.35
    twist.probe_abs = 1.0
    cfg.curriculum["speed_levels"] = CurriculumTermCfg(
        func=speed_frontier,
        params={"command_name": "twist", "x_start": SPEED_X_START, "x_max": SPEED_X_MAX},
    )


def leg_unlock_env_cfg(play: bool = False) -> ManagerBasedRlEnvCfg:
    cfg = dhav1w_phase1_highspeed_env_cfg(play=play)
    cfg.episode_length_s = 20.0
    apply_baseline_v2(cfg)
    apply_speed_terrain(cfg)
    apply_leg_unlock(cfg)
    if not play:
        apply_speed_commands(cfg)
    return cfg
