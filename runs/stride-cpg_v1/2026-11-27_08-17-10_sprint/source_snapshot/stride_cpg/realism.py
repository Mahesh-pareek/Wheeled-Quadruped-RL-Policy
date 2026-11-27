"""Realistic sensing and actuation for any PR #14 stage env (any source snapshot).

``augment(cfg)`` is applied on top of the stage's own ``env_cfg()`` (after the
IDH/RMA ``envaug.augment``). With XT_REAL unset it only adds the estimator's
observation groups when the estimator is on, so the env is otherwise unchanged.

What changes with XT_REAL=1 (see config.py for the ranges):

1. Attitude: the actor's ``projected_gravity`` comes from a complementary IMU
   filter (DriveLab's model, PR #19 drivelab/realism.py): the gyro propagates the
   body-frame "down" estimate and the accelerometer pulls it back with time
   constant tau, so sustained acceleration tilts it. tau is drawn per episode; a
   fraction of robots keep the ideal attitude.
2. Gyro bias: a per-episode residual bias is added to the gyro the actor and its
   heading filter read (the deployed policy calibrates most of the bias out at
   standstill, so only the residual is trained).
3. Latency: the actuators' command lag is drawn once and held for the whole
   episode (PR #14 resampled it every physics step, which averages it away).
4. Motors: leg Kp, Kd and leg/wheel torque limits scaled per episode.
5. Payload: the evaluator's rigid top box, up to XT_REAL_PAYLOAD_KG.
6. Terrain (XT_REAL_TERRAIN=1): grass-field tiles with rough ground and bumps.

The critic keeps the simulator's true values (asymmetric actor-critic).

Estimator groups (XT_EST_MODE != off):
    est_hist    (F x 60)   the actor's own 60-value frames, corrupted exactly as the
                           actor sees them, over the last F policy steps
    est_target  (6 x 3)    true projected gravity over the last 6 policy steps
"""
import copy
import dataclasses
import math

import torch

from mjlab.managers import EventTermCfg, SceneEntityCfg
from mjlab.managers.observation_manager import ObservationGroupCfg, ObservationTermCfg

from . import config

GRAVITY = 9.81
ACTOR_TERMS = ("command", "base_ang_vel", "projected_gravity", "joint_pos", "joint_vel", "actions", "pose_commands")


# ---- per-episode state ---------------------------------------------------------------
def _state(env):
    state = getattr(env, "_xt_real", None)
    if state is None:
        n, d = env.num_envs, env.device
        state = dict(stamp=-1, g=torch.zeros(n, 3, device=d), v=torch.zeros(n, 3, device=d),
                     tau=torch.zeros(n, device=d), fresh=torch.ones(n, dtype=torch.bool, device=d),
                     bias=torch.zeros(n, 3, device=d))
        state["g"][:, 2] = -1.0
        env._xt_real = state
        _sample(env, torch.arange(n, device=d))
    return state


def _sample(env, env_ids):
    state = env._xt_real
    k = env_ids.numel()
    d = env.device
    lo, hi = config.TAU
    tau = lo + (hi - lo) * torch.rand(k, device=d)
    ideal = torch.rand(k, device=d) < config.IDEAL_FRAC
    state["tau"][env_ids] = torch.where(ideal, torch.zeros_like(tau), tau)
    bias = (2.0 * torch.rand(k, 3, device=d) - 1.0)
    bias[:, :2] *= config.GBIAS_XY
    bias[:, 2] *= config.GBIAS_Z
    state["bias"][env_ids] = bias
    state["fresh"][env_ids] = True


def reset_realism(env, env_ids):
    _state(env)
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    _sample(env, env_ids.to(env.device, dtype=torch.long))


def complementary_step(g, gyro, specific_force, dt, tau):
    """Batched DriveLab filter step. g, gyro, specific_force: (N, 3); tau: (N,) > 0."""
    g = g - dt * torch.cross(gyro, g, dim=-1)
    norm = specific_force.norm(dim=-1, keepdim=True)
    pull = torch.where(norm > 1e-6, -specific_force / norm.clamp_min(1e-6), g)
    g = g + (dt / tau).unsqueeze(-1) * (pull - g)
    return g / g.norm(dim=-1, keepdim=True).clamp_min(1e-6)


def _update(env):
    """Advance the IMU filter once per policy step (cached on the step counter)."""
    state = _state(env)
    stamp = int(env.common_step_counter)
    if state["stamp"] == stamp:
        return state
    data = env.scene["robot"].data
    true_g = data.projected_gravity_b
    v = data.root_link_lin_vel_w
    dt = float(env.step_dt)
    fresh = state["fresh"]
    if state["stamp"] >= 0:
        accel_w = (v - state["v"]) / dt
        accel_w[:, 2] += GRAVITY                       # specific force = a - g_world
        from mjlab.utils.lab_api.math import quat_apply_inverse
        force_b = quat_apply_inverse(data.root_link_quat_w, accel_w)
        tau = state["tau"].clamp_min(1e-3)
        g = state["g"]
        substeps = 4                                   # filter at 4x the policy rate
        gyro = data.root_link_ang_vel_b
        for _ in range(substeps):
            g = complementary_step(g, gyro, force_b, dt / substeps, tau)
        ideal = state["tau"] <= 0.0
        g = torch.where(ideal.unsqueeze(-1), true_g, g)
        state["g"] = torch.where(fresh.unsqueeze(-1), true_g, g)
    else:
        state["g"] = true_g.clone()
    state["v"] = v.clone()
    fresh.zero_()
    state["stamp"] = stamp
    return state


# ---- observation terms ------------------------------------------------------------------
def imu_gravity(env):
    """Projected gravity as the robot's attitude filter reports it."""
    return _update(env)["g"].clone()


def true_gravity(env):
    return env.scene["robot"].data.projected_gravity_b.clone()


def _bias_gyro(observations_module):
    """Wrap the snapshot's measured_gyro so the actor and its heading filter both read the biased gyro."""
    original = observations_module.measured_gyro
    if getattr(original, "_xt_biased", False):
        return

    def measured_gyro(env, sensor_name="robot/imu_ang_vel", noise=0.2):
        stamp = int(env.common_step_counter)
        cached = getattr(env, "_stride_gyro", None)
        if cached is not None and cached[0] == stamp and getattr(env, "_xt_gyro_biased", -1) == stamp:
            return cached[1]
        gyro = original(env, sensor_name=sensor_name, noise=noise)
        gyro = gyro + _state(env)["bias"]
        env._stride_gyro = (stamp, gyro)
        env._xt_gyro_biased = stamp
        return gyro

    measured_gyro._xt_biased = True
    observations_module.measured_gyro = measured_gyro


# ---- config surgery -------------------------------------------------------------------------
def _sim_dt():
    import os
    return float(os.environ.get("STRIDE_SIM_DT", "0.005"))


def _hold_latency(cfg):
    robot = cfg.scene.entities["robot"]
    steps = int(round(config.DELAY_MS / 1000.0 / _sim_dt()))
    period = int(math.ceil(cfg.episode_length_s / _sim_dt())) + 1
    robot.articulation = dataclasses.replace(robot.articulation, actuators=tuple(
        dataclasses.replace(a, delay_min_lag=0, delay_max_lag=steps, delay_update_period=period,
                            delay_hold_prob=0.0)
        for a in robot.articulation.actuators))
    return steps


def _motor_events(cfg):
    from mjlab.envs.mdp.dr import effort_limits, pd_gains
    robot = cfg.scene.entities["robot"]
    names = [a.target_names_expr for a in robot.articulation.actuators]
    legs = [i for i, expr in enumerate(names) if not any("wheel" in e for e in expr)]
    cfg.events["xt_leg_gains"] = EventTermCfg(func=pd_gains, mode="reset", params=dict(
        kp_range=config.KP, kd_range=config.KD, asset_cfg=SceneEntityCfg("robot", actuator_ids=legs)))
    cfg.events["xt_effort"] = EventTermCfg(func=effort_limits, mode="reset", params=dict(
        effort_limit_range=config.EFFORT, asset_cfg=SceneEntityCfg("robot")))


def _payload(cfg):
    from .payload import rigid_payload_reset
    inertia = cfg.events.get("base_inertia")
    if inertia is None:
        return
    cfg.events["base_inertia"] = dataclasses.replace(inertia, func=rigid_payload_reset, mode="reset",
        interval_range_s=None, is_global_time=False, params={
            "asset_cfg": inertia.params["asset_cfg"], "zero_frac": config.PAYLOAD_ZERO,
            "max_mass": config.PAYLOAD_KG, "offset_xy": 0.07, "height": 0.14, "corner_fraction": 0.3})


def _terrain(cfg):
    from mjlab.terrains import BoxFlatTerrainCfg, HfRandomUniformTerrainCfg, TerrainGeneratorCfg
    from .terrain import SphereBumpTerrainCfg
    cfg.scene.terrain.terrain_type = "generator"
    cfg.scene.terrain.terrain_generator = TerrainGeneratorCfg(
        seed=19019, size=(16.0, 16.0), border_width=80.0, num_rows=4, num_cols=4,
        curriculum=False, difficulty_range=(0.0, 1.0), sub_terrains={
            "flat": BoxFlatTerrainCfg(proportion=0.4),
            "rough": HfRandomUniformTerrainCfg(proportion=0.3, noise_range=(0.005, 0.04),
                                               noise_step=0.005, downsampled_scale=0.2, horizontal_scale=0.2),
            "bumps": SphereBumpTerrainCfg(proportion=0.3, height_range=(0.03, 0.10), spacing=1.1,
                                          radius=0.30)})


def _estimator_groups(cfg):
    groups = cfg.observations
    actor = groups["actor"]
    terms = {name: copy.deepcopy(term) for name, term in actor.terms.items() if name != "heading_feat"}
    if tuple(terms) != ACTOR_TERMS:
        raise ValueError(f"Unexpected actor terms {tuple(actor.terms)}; estimator expects {ACTOR_TERMS}")
    hist = copy.deepcopy(actor)
    hist.terms = terms
    hist.history_length = config.EST_FRAMES
    groups["est_hist"] = hist
    target = copy.deepcopy(actor)
    target.terms = {"gravity": ObservationTermCfg(func=true_gravity)}
    target.enable_corruption = False
    target.history_length = 6
    groups["est_target"] = target


def augment(cfg):
    import os
    import iterations.stride_control.observations as observations  # shared gyro cache with PR #14 terms
    # Stronger body-orientation penalty (sprint driver: its 24-27 deg tilt spikes at 8.5 m/s trip the
    # gate's wobble guard). Applies with or without realistic sensing.
    scale = float(os.environ.get("XT_ORIENT_SCALE", "1.0"))
    if scale != 1.0:
        cfg.rewards["flat_orientation"].weight *= scale
    if config.REAL:
        actor = cfg.observations["actor"]
        names = tuple(actor.terms)
        if names[:7] != ACTOR_TERMS or names[7:] != ("heading_feat",):
            raise ValueError(f"Unexpected actor terms {names}")
        actor.terms["projected_gravity"].func = imu_gravity
        actor.terms["projected_gravity"].params = {}
        _bias_gyro(observations)
        # env_cfg bound the original function object at import; point the term at the biased one.
        actor.terms["base_ang_vel"].func = observations.measured_gyro
        cfg.events["xt_realism_reset"] = EventTermCfg(func=reset_realism, mode="reset")
        _hold_latency(cfg)
        _motor_events(cfg)
        _payload(cfg)
        # The recovery profile already trains on its own bump tiles (with a tile-boundary termination).
        if config.TERRAIN and "recovery_tile_boundary" not in cfg.terminations:
            _terrain(cfg)
    if config.EST_MODE != "off":
        _estimator_groups(cfg)
    return cfg
