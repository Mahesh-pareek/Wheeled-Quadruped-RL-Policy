"""stride-cpg/version-1 environment: PR #14 stride-control env + the changes below.

1. Leg actuators on the measured o40 envelope (actuator.py).
2. Rear legs' default pose = front legs' (thigh 0.65, calf -1.44): every axle under its shoulder.
3. Leg actions: CPG oscillator + IK + bounded residuals (cpg.py); wheels unchanged.
4. Actor/critic 'actions' observation = previous action in PR #14 deploy units (16 values);
   extra 'cpg_state' term (12 values x 6 frames) appended after 'heading_feat'.
5. Rewards: pitch_excess, foot_under_shoulder, stronger hip deviation, measured-speed margin,
   shoulder-aligned zero stance. Pose-command pitch range narrowed to +-0.05 rad.
6. Speed x terrain grid curriculum (curriculum.py); grid terrain except in the recovery profile.
7. Realistic sensing/actuation from stride-estimator (realism.py, XT_REAL=1).

Training profile, caps etc. use PR #14's STRIDE_* variables; new ones are STRIDE_CPG_*,
STRIDE_GRID_*, STRIDE_W_* (reward weights).
"""
import dataclasses
import os

from mjlab.managers import CurriculumTermCfg, RewardTermCfg, SceneEntityCfg
from mjlab.managers.observation_manager import ObservationTermCfg

from iterations.stride_control.env_cfg import env_cfg as stride_env_cfg
from . import realism, terms
from .actuator import to_measured
from .cpg import Q_STAND, CpgLegActionCfg, CpgParams
from .curriculum import GridCommandCfg, grid_curriculum

LEGS = ("FL", "FR", "RL", "RR")


def _w(name, default):
    return float(os.environ.get(f"STRIDE_W_{name}", default))


def _grid_terrain(cfg):
    from mjlab.terrains import BoxFlatTerrainCfg, HfRandomUniformTerrainCfg, TerrainGeneratorCfg
    from .terrain import SphereBumpTerrainCfg
    cfg.scene.terrain.terrain_type = "generator"
    cfg.scene.terrain.terrain_generator = TerrainGeneratorCfg(
        seed=27011, size=(20.0, 20.0), border_width=80.0,
        num_rows=int(os.environ.get("STRIDE_GRID_TERRAIN_ROWS", "6")), num_cols=6,
        curriculum=True, difficulty_range=(0.0, 1.0), sub_terrains={
            "flat": BoxFlatTerrainCfg(proportion=0.34),
            "rough": HfRandomUniformTerrainCfg(proportion=0.33, noise_range=(0.0, 0.05),
                                               noise_step=0.005, downsampled_scale=0.2,
                                               horizontal_scale=0.2, scale_with_difficulty=True),
            "bumps": SphereBumpTerrainCfg(proportion=0.33, height_range=(0.03, 0.14), spacing=1.1,
                                          radius=0.30)})
    cfg.scene.terrain.max_init_terrain_level = 0


def env_cfg(play=False):
    profile = os.environ.get("STRIDE_PROFILE", "mixed")
    cfg = stride_env_cfg(play=play)

    # ---- robot: shoulder-aligned default pose, measured leg actuators ----
    robot = cfg.scene.entities["robot"]
    joint_pos = dict(robot.init_state.joint_pos)
    for leg in ("RL", "RR"):
        joint_pos[f"{leg}_thigh_joint"] = Q_STAND[1]
        joint_pos[f"{leg}_calf_joint"] = Q_STAND[2]
    robot.init_state = dataclasses.replace(robot.init_state, joint_pos=joint_pos)
    robot.articulation = dataclasses.replace(robot.articulation, actuators=tuple(
        a if any("wheel" in e for e in a.target_names_expr) else to_measured(a)
        for a in robot.articulation.actuators))

    # ---- realism (needs PR #14's exact actor term list, so before cpg_state) ----
    realism.augment(cfg)

    # ---- actions: CPG legs, wheels unchanged, PR #14 term order ----
    params = CpgParams()
    actions = {}
    for leg in LEGS:
        actions[f"Pos_{leg}"] = CpgLegActionCfg(
            entity_name="robot", actuator_names=(f"{leg}_hip_joint", f"{leg}_thigh_joint", f"{leg}_calf_joint"),
            leg=leg, params=params)
        actions[f"Vel_{leg}"] = cfg.actions[f"Vel_{leg}"]
    cfg.actions = actions

    # ---- observations ----
    for group in ("actor", "critic"):
        # Log (term + env ids) and zero any NaN/Inf instead of crashing the run (S0 crash, 27 Nov).
        cfg.observations[group].nan_policy = os.environ.get("STRIDE_NAN_POLICY", "warn")
        obs = cfg.observations[group].terms
        obs["actions"] = ObservationTermCfg(func=terms.target_equivalent_action)
        obs["cpg_state"] = ObservationTermCfg(func=terms.cpg_state)

    # ---- commands ----
    old = cfg.commands["twist"]
    cfg.commands["twist"] = GridCommandCfg(**{f.name: getattr(old, f.name) for f in dataclasses.fields(old)})
    pose = cfg.commands["base_pose"]
    pose.ranges.pitch = (-0.05, 0.05)

    # ---- rewards ----
    rw = cfg.rewards
    rw["joint_deviation_hip"].weight = _w("HIP", "-1.0")
    rw["zero_stance"] = RewardTermCfg(func=terms.zero_stance, weight=_w("ZERO_STANCE", "-2.0"))
    rw["joint_speed_margin"] = RewardTermCfg(func=terms.joint_speed_margin, weight=_w("SPEED_MARGIN", "-0.3"))
    rw["pitch_excess"] = RewardTermCfg(func=terms.pitch_excess, weight=_w("PITCH", "-30.0"),
        params={"limit_deg": float(os.environ.get("STRIDE_PITCH_LIMIT_DEG", "6.0"))})
    rw["foot_under_shoulder"] = RewardTermCfg(func=terms.foot_under_shoulder, weight=_w("SHOULDER", "-5.0"))
    if os.environ.get("STRIDE_GAIT_GATE", "0") == "1":
        # gallop-cpg v2: the oscillator must drive the fast run (see curriculum.py for the promotion gate)
        v_on = float(os.environ.get("STRIDE_CPG_V_GAIT", "3.5"))
        rw["cpg_engagement"] = RewardTermCfg(func=terms.cpg_engagement, weight=_w("ENGAGE", "-4.0"),
                                             params={"r_min": float(os.environ.get("STRIDE_GATE_R", "0.5")) + 0.1, "v_on": v_on})
        rw["residual_size"] = RewardTermCfg(func=terms.residual_size, weight=_w("RESIDUAL", "-2.0"))
        rw["phase_contact"] = RewardTermCfg(func=terms.phase_contact, weight=_w("PHASE", "1.0"), params={"v_on": v_on})
    if _w("HARDSTOP", "0") != 0.0:
        rw["hard_stop_margin"] = RewardTermCfg(func=terms.hard_stop_margin, weight=_w("HARDSTOP", "0"))

    # ---- grid curriculum ----
    if profile != "recovery":
        _grid_terrain(cfg)
    cfg.curriculum = {"grid": CurriculumTermCfg(func=grid_curriculum, params={"command_name": "twist"})}
    return cfg
