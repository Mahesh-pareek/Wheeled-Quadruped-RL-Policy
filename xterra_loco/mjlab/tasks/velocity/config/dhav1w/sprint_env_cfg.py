"""The S1 to S5 sprint tasks: roll close to the wheel cap, reliably.

Implements ``docs/DHAV_Hy_High_Speed_LLD.md`` on top of phase1's recipe. The actor's
60-d frame, 6-frame history and 16-d action are unchanged, and so are the MJCF and
``dhav1w_constants.py``. The critic layout is frozen across stages, because warm
starts load strictly.

Differences from the design doc, from what we learned since:

* The organisers say the 10 cm obstacles are gradual, like a bumpy road or pothole,
  and rare. So smooth dips and bumps get the largest share, features are sparse, and
  the true box edges (T6, T7) are not trained.
* Heightfield cells stay at the repo's measured 0.2 m overflow bound, not 0.1 m.
* Motor-limit randomisation is left out: mjlab's ``effort_limits`` does not reach
  the DC motor curve this robot's actuators use.
"""

from __future__ import annotations

import copy
import dataclasses
import math

from mjlab.envs import ManagerBasedRlEnvCfg
from mjlab.managers import CurriculumTermCfg, TerminationTermCfg
from mjlab.managers.event_manager import EventTermCfg
from mjlab.managers.observation_manager import ObservationTermCfg
from mjlab.managers.reward_manager import RewardTermCfg
from mjlab.managers.scene_entity_config import SceneEntityCfg
from mjlab.sensor import ContactMatch, ContactSensorCfg, ObjRef, RingPatternCfg, TerrainHeightSensorCfg
from mjlab.terrains import BoxFlatTerrainCfg, TerrainGeneratorCfg

from xterra_loco.mjlab.assets.dhav1w import get_dhav1w_robot_cfg
from xterra_loco.mjlab.assets.dhav1w.dhav1w_constants import FULL_COLLISION
from xterra_loco.mjlab.tasks.velocity.mdp import domain_randomization as xdr
from xterra_loco.mjlab.tasks.velocity.mdp import observations as xo
from xterra_loco.mjlab.tasks.velocity.mdp import sprint_events as se
from xterra_loco.mjlab.tasks.velocity.mdp import sprint_rewards as sr
from xterra_loco.mjlab.tasks.velocity.mdp.commands import UniformBasePoseCommandCfg
from xterra_loco.mjlab.tasks.velocity.mdp.sprint_commands import SprintVelocityCommandCfg
from xterra_loco.mjlab.tasks.velocity.mdp.sprint_curriculum import sprint_curriculum
from xterra_loco.mjlab.terrains.field_terrain import FieldTerrainCfg

from .env_cfgs import LEG_JOINT_NAMES, LEG_ORDER, WHEEL_JOINT_NAMES
from .phase1_env_cfg import dhav1w_phase1_env_cfg

STAGES = ("S1", "S2", "S3", "S4", "S5")

_STANCE_HEIGHT_M = 0.44049
_TILE_M = 24.0
_NUM_ROWS = 10
_TRUNK_MASS_KG = 8.07906075
_PHYSICS_DT = 0.005
_CONTROL_DT = 0.02


def _alpha(added_kg: float) -> float:
    """The log-mass parameter for adding ``added_kg`` to the trunk."""
    return 0.5 * math.log((_TRUNK_MASS_KG + added_kg) / _TRUNK_MASS_KG)


@dataclasses.dataclass(frozen=True)
class StageCfg:
    friction: tuple[float, float]
    crr: tuple[float, float]
    crr_tail: float
    added_mass: tuple[float, float]
    payload_zero_frac: float
    com_xy: float
    com_z: tuple[float, float]
    leg_delay_s: tuple[float, float]
    wheel_delay_s: float
    push_n: float
    push_duration_s: tuple[float, float]
    terrain: dict
    init_cap_flat: float
    init_cap_rough: float
    speed_yaw_scale: float
    yaw_weight: float
    terminate_on_self_contact: bool
    termination_penalty: bool
    leg_power: bool


_T0 = ("flat", None)
_FAMILY = {
    "T1": lambda share: FieldTerrainCfg(proportion=share, kind="perlin", amplitude=0.05, lattice=3.0),
    "T2": lambda share: FieldTerrainCfg(proportion=share, kind="wave", amplitude=0.05, wavelength=(1.0, 1.5)),
    "T3": lambda share: FieldTerrainCfg(proportion=share, kind="noise", amplitude=0.05, lattice=1.0),
    "T4": lambda share: FieldTerrainCfg(proportion=share, kind="dip_bump", amplitude=0.10, radius=(0.4, 0.8), count=(4, 16)),
    "T5": lambda share: FieldTerrainCfg(proportion=share, kind="sharp_dip_bump", amplitude=0.10, radius=(0.4, 0.8), count=(4, 12)),
}
_SMOOTH = {"T0": 0.40, "T1": 0.15, "T2": 0.05, "T3": 0.05, "T4": 0.35}
_ALL = {"T0": 0.35, "T1": 0.15, "T2": 0.05, "T3": 0.05, "T4": 0.30, "T5": 0.10}

STAGE_CFGS: dict[str, StageCfg] = {
    "S1": StageCfg(
        friction=(0.5, 1.0), crr=(0.02, 0.12), crr_tail=0.0,
        added_mass=(0.0, 0.0), payload_zero_frac=0.0, com_xy=0.02, com_z=(0.0, 0.0),
        leg_delay_s=(0.005, 0.020), wheel_delay_s=0.0,
        push_n=0.0, push_duration_s=(0.1, 0.1),
        terrain={"T0": 1.0}, init_cap_flat=0.5, init_cap_rough=0.5,
        speed_yaw_scale=0.3, yaw_weight=1.0,
        terminate_on_self_contact=False, termination_penalty=False, leg_power=False,
    ),
    "S2": StageCfg(
        friction=(0.4, 1.0), crr=(0.02, 0.12), crr_tail=0.0,
        added_mass=(8.0, 12.0), payload_zero_frac=0.2, com_xy=0.05, com_z=(0.0, 0.10),
        leg_delay_s=(0.005, 0.020), wheel_delay_s=0.010,
        push_n=100.0, push_duration_s=(0.1, 0.1),
        terrain={"T0": 1.0}, init_cap_flat=2.5, init_cap_rough=2.5,
        speed_yaw_scale=1.0, yaw_weight=1.5,
        terminate_on_self_contact=True, termination_penalty=True, leg_power=False,
    ),
    "S3": StageCfg(
        friction=(0.3, 1.0), crr=(0.02, 0.15), crr_tail=0.0,
        added_mass=(8.0, 12.0), payload_zero_frac=0.2, com_xy=0.07, com_z=(0.0, 0.14),
        leg_delay_s=(0.0, 0.025), wheel_delay_s=0.020,
        push_n=200.0, push_duration_s=(0.1, 0.1),
        terrain=_SMOOTH, init_cap_flat=2.5, init_cap_rough=1.0,
        speed_yaw_scale=1.0, yaw_weight=1.5,
        terminate_on_self_contact=True, termination_penalty=True, leg_power=False,
    ),
    "S4": StageCfg(
        friction=(0.3, 1.0), crr=(0.02, 0.15), crr_tail=0.0,
        added_mass=(8.0, 12.0), payload_zero_frac=0.2, com_xy=0.07, com_z=(0.0, 0.14),
        leg_delay_s=(0.0, 0.025), wheel_delay_s=0.020,
        push_n=200.0, push_duration_s=(0.1, 0.1),
        terrain=_ALL, init_cap_flat=2.5, init_cap_rough=1.0,
        speed_yaw_scale=1.0, yaw_weight=1.5,
        terminate_on_self_contact=True, termination_penalty=True, leg_power=True,
    ),
    "S5": StageCfg(
        friction=(0.2, 1.0), crr=(0.02, 0.15), crr_tail=0.05,
        added_mass=(8.0, 15.0), payload_zero_frac=0.2, com_xy=0.09, com_z=(0.0, 0.18),
        leg_delay_s=(0.0, 0.040), wheel_delay_s=0.040,
        push_n=300.0, push_duration_s=(0.10, 0.15),
        terrain=_ALL, init_cap_flat=2.5, init_cap_rough=1.0,
        speed_yaw_scale=1.0, yaw_weight=1.5,
        terminate_on_self_contact=True, termination_penalty=True, leg_power=True,
    ),
}


def _terrain_generator(stage: StageCfg, play: bool) -> TerrainGeneratorCfg:
    sub_terrains = {}
    for family, share in stage.terrain.items():
        if family == "T0":
            sub_terrains["flat"] = BoxFlatTerrainCfg(proportion=share)
        else:
            sub_terrains[family] = _FAMILY[family](share)
    return TerrainGeneratorCfg(
        seed=42,
        size=(_TILE_M, _TILE_M),
        border_width=10.0 if play else 50.0,
        num_rows=5 if play else _NUM_ROWS,
        num_cols=len(sub_terrains),
        curriculum=True,
        difficulty_range=(0.0, 1.0),
        sub_terrains=sub_terrains,
    )


def _robot_cfg(stage: StageCfg, play: bool):
    """Self-collision on, plus the stage's actuator delays. Values stay in the constants."""
    # contype 2 marks the robot; conaffinity 3 accepts robot (2) and terrain (1).
    collision = dataclasses.replace(FULL_COLLISION, contype=2, conaffinity=3)
    robot = get_dhav1w_robot_cfg(delayed=not play)
    articulation = robot.articulation
    if not play:
        leg_lo = int(round(stage.leg_delay_s[0] / _PHYSICS_DT))
        leg_hi = int(round(stage.leg_delay_s[1] / _PHYSICS_DT))
        wheel_hi = int(round(stage.wheel_delay_s / _PHYSICS_DT))
        actuators = []
        for actuator in articulation.actuators:
            is_wheel = any("wheel" in expr for expr in actuator.target_names_expr)
            if is_wheel and wheel_hi > 0:
                actuator = dataclasses.replace(
                    actuator, delay_min_lag=0, delay_max_lag=wheel_hi, delay_update_period=0
                )
            elif not is_wheel:
                actuator = dataclasses.replace(
                    actuator, delay_min_lag=leg_lo, delay_max_lag=leg_hi, delay_update_period=0
                )
            actuators.append(actuator)
        articulation = dataclasses.replace(articulation, actuators=tuple(actuators))
    return dataclasses.replace(robot, collisions=(collision,), articulation=articulation)


def _apply_rewards(cfg: ManagerBasedRlEnvCfg, stage: StageCfg) -> None:
    R = RewardTermCfg
    rewards = cfg.rewards
    rewards["track_lin_vel_x"].weight = 1.5
    rewards["track_lin_vel_x"].params = {"command_name": "twist", "k": 0.2, "std_min": 0.1, "std_max": 0.7}
    rewards["track_avg_lin_vel_xy"].params = {**rewards["track_avg_lin_vel_xy"].params, "std_max": 0.5}
    rewards["track_lin_vel_y"].weight = 0.75
    rewards.pop("track_lin_vel_y_lin", None)
    rewards["track_ang_vel_z"].weight = stage.yaw_weight
    rewards.pop("directional_progress", None)
    rewards["capped_progress"] = R(
        func=sr.capped_progress, weight=0.5, params={"command_name": "twist", "v_limit": 3.6}
    )
    rewards["self_contact"] = R(func=sr.self_contact, weight=-5.0, params={"sensor_name": "self_contact"})
    rewards["same_side_clearance"] = R(func=sr.same_side_clearance, weight=-1.0, params={"margin": 0.03})
    rewards["leg_order"] = R(func=sr.leg_order, weight=-5.0, params={"threshold": 0.02})
    if stage.termination_penalty:
        # -30 per event. mjlab multiplies the weight by dt.
        rewards["termination"] = R(func=sr.termination_event, weight=-30.0 / _CONTROL_DT, params={})

    rewards["lin_vel_z"] = R(func=sr.lin_vel_z_terrain_scaled, weight=-2.0, params={"rough_scale": 0.5})
    dwell = rewards["wheel_air_dwell"]
    rewards["wheel_air_dwell"] = R(
        func=sr.wheel_air_dwell_terrain_scaled,
        weight=dwell.weight,
        params={**dwell.params, "rough_scale": 0.2},
    )
    if stage.leg_power:
        rewards["leg_power_per_distance"] = R(
            func=sr.leg_power_per_distance,
            weight=-1.0,
            params={"asset_cfg": SceneEntityCfg("robot", joint_names=LEG_JOINT_NAMES)},
        )
    if len(stage.terrain) > 1:
        rewards["base_height"].params = {**rewards["base_height"].params, "height_sensor_name": "base_clearance"}


def _apply_critic(cfg: ManagerBasedRlEnvCfg) -> None:
    """Privileged terms the critic keeps from S1 onward. The actor never sees them."""
    wheels = SceneEntityCfg("robot", geom_names=tuple(f"{leg}_wheel_collision" for leg in LEG_ORDER))
    terms = cfg.observations["critic"].terms
    terms["rolling_resistance"] = ObservationTermCfg(func=sr.rolling_resistance_obs)
    terms["wheel_friction"] = ObservationTermCfg(func=sr.wheel_friction_obs, params={"wheel_cfg": wheels})
    terms["payload"] = ObservationTermCfg(func=xo.payload_system_privileged)
    terms["self_contact"] = ObservationTermCfg(func=sr.self_contact_obs, params={"sensor_name": "self_contact"})
    terms["clearance"] = ObservationTermCfg(func=sr.clearance_obs)
    for name in ("rolling_resistance", "wheel_friction", "payload", "self_contact", "clearance"):
        terms[name].clip = (-100.0, 100.0)


def _apply_events(cfg: ManagerBasedRlEnvCfg, stage: StageCfg) -> None:
    events = cfg.events
    events["foot_friction"].params["ranges"] = stage.friction
    events.pop("push_robot", None)

    inertia = events["base_inertia"]
    events["base_inertia"] = dataclasses.replace(
        inertia,
        func=xdr.pseudo_inertia_with_zero_frac,
        mode="reset",
        interval_range_s=None,
        is_global_time=False,
        params={
            **inertia.params,
            "alpha_range": (_alpha(stage.added_mass[0]), _alpha(stage.added_mass[1])),
            "t1_range": (-stage.com_xy, stage.com_xy),
            "t2_range": (-stage.com_xy, stage.com_xy),
            "t3_range": stage.com_z,
            "zero_frac": stage.payload_zero_frac,
            "fixed_zero": False,
        },
    )
    events["sample_crr"] = EventTermCfg(
        func=se.sample_rolling_resistance,
        mode="reset",
        params={"crr_range": stage.crr, "tail_prob": stage.crr_tail, "tail_max": 0.25},
    )
    events["rolling_resistance"] = EventTermCfg(
        func=se.rolling_resistance_torque,
        mode="step",
        params={"wheel_cfg": SceneEntityCfg("robot", joint_names=WHEEL_JOINT_NAMES)},
    )
    if stage.push_n > 0.0:
        events["trunk_push"] = EventTermCfg(
            func=xdr.foot_impulse,
            mode="step",
            params={
                "asset_cfg": SceneEntityCfg("robot", body_names=("base",)),
                "max_force_n": stage.push_n,
                "duration_s": stage.push_duration_s,
                "cooldown_s": (4.0, 8.0),
            },
        )


def sprint_env_cfg(stage_name: str, play: bool = False) -> ManagerBasedRlEnvCfg:
    stage = STAGE_CFGS[stage_name]
    cfg = dhav1w_phase1_env_cfg(play=play)
    cfg.episode_length_s = 20.0
    cfg.scene.entities = {"robot": _robot_cfg(stage, play)}

    sensors = [
        ContactSensorCfg(
            name="self_contact",
            primary=ContactMatch(mode="subtree", pattern="base", entity="robot"),
            secondary=ContactMatch(mode="subtree", pattern="base", entity="robot"),
            fields=("found", "force"),
            reduce="none",
            num_slots=1,
            history_length=4,
        ),
    ]
    if len(stage.terrain) > 1:
        sensors.append(
            TerrainHeightSensorCfg(
                name="base_clearance",
                frame=ObjRef(type="body", name="base", entity="robot"),
                pattern=RingPatternCfg.single_ring(radius=0.2, num_samples=4),
                max_distance=8.0,
                include_geom_groups=(0,),
                ray_alignment="yaw",
                reduction="min",
            )
        )
    cfg.scene.sensors = (cfg.scene.sensors or ()) + tuple(sensors)

    # ---- terrain ----
    generator = _terrain_generator(stage, play)
    cfg.scene.terrain.terrain_type = "generator"
    cfg.scene.terrain.terrain_generator = generator
    cfg.scene.terrain.max_init_terrain_level = generator.num_rows - 1 if play else 0

    # ---- commands ----
    old = cfg.commands["twist"]
    twist = SprintVelocityCommandCfg(
        **{f.name: getattr(old, f.name) for f in dataclasses.fields(old)},
    )
    twist.speed_yaw_scale = stage.speed_yaw_scale
    twist.heading_command = False
    twist.ranges.heading = None
    twist.rel_heading_envs = 0.0
    twist.rel_standing_envs = 0.0
    twist.rel_forward_envs = 0.0
    twist.rel_world_envs = 0.0
    twist.rel_probe_envs = 0.0
    twist.rel_atcap_envs = 0.0
    twist.rel_lowspeed_envs = 0.0
    twist.ranges.lin_vel_x = (-0.5, stage.init_cap_flat)
    twist.ranges.lin_vel_y = (-1.0, 1.0)
    twist.ranges.ang_vel_z = (-1.0, 1.0)
    twist.resampling_time_range = (10.0, 10.0)
    cfg.commands["twist"] = twist

    # The RC cannot send a pose command, so it stays at nominal. This keeps the 60-d frame.
    pose = cfg.commands["base_pose"]
    assert isinstance(pose, UniformBasePoseCommandCfg)
    pose.default_height = _STANCE_HEIGHT_M
    pose.rel_default_envs = 1.0
    pose.ranges.height = (0.0, 0.0)
    pose.ranges.pitch = (0.0, 0.0)
    pose.ranges.roll = (0.0, 0.0)
    if len(stage.terrain) > 1:
        pose.height_sensor_name = "base_clearance"

    _apply_rewards(cfg, stage)
    _apply_critic(cfg)
    _apply_events(cfg, stage) if not play else None
    if play:
        cfg.events.pop("rolling_resistance", None)
        return cfg

    # ---- terminations and curriculum ----
    cfg.terminations["bad_root_state"].params = {
        **cfg.terminations["bad_root_state"].params,
        "max_lin_vel": 12.0,
    }
    if stage.terminate_on_self_contact:
        cfg.terminations["self_contact"] = TerminationTermCfg(
            func=sr.self_contact_termination, params={"sensor_name": "self_contact"}
        )
    cfg.curriculum = {
        "sprint": CurriculumTermCfg(
            func=sprint_curriculum,
            params={
                "command_name": "twist",
                "init_cap_flat": stage.init_cap_flat,
                "init_cap_rough": stage.init_cap_rough,
            },
        ),
    }
    return copy.deepcopy(cfg)
