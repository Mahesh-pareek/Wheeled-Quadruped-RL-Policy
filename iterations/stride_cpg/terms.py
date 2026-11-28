"""Observation, reward and termination terms for stride-cpg."""
import math

import torch

LEGS = ("FL", "FR", "RL", "RR")


def _cpg_terms(env):
    return [env.action_manager.get_term(f"Pos_{leg}") for leg in LEGS]


# ---- observations -----------------------------------------------------------------------
def cpg_state(env):
    """(N, 12): per leg cos(theta), sin(theta), r."""
    return torch.cat([t.state() for t in _cpg_terms(env)], dim=-1)


def target_equivalent_action(env):
    """(N, 16) previous action in PR #14's deploy units: legs (q_target - default) / scale,
    wheels their raw action. Keeps the 60-value frame identical to the evaluator's contract."""
    scale = torch.tensor([0.125, 0.25, 0.25], device=env.device)
    parts = []
    for leg in LEGS:
        pos = env.action_manager.get_term(f"Pos_{leg}")
        parts.append((pos.q_target - pos.default) / scale)
        parts.append(env.action_manager.get_term(f"Vel_{leg}").raw_action)
    return torch.cat(parts, dim=-1)


# ---- rewards ---------------------------------------------------------------------------------
def pitch_excess(env, limit_deg=6.0, launch_s=3.0, launch_gain=2.0):
    """Squared body pitch beyond +-limit (either direction), doubled during a launch."""
    g = env.scene["robot"].data.projected_gravity_b
    pitch = torch.asin(g[:, 0].clamp(-1.0, 1.0))
    excess = (pitch.abs() - math.radians(limit_deg)).clamp(min=0.0)
    cmd = env.command_manager.get_command("twist")[:, 0]
    launching = (env.episode_length_buf * env.step_dt < launch_s) & (cmd > 3.0)
    return excess.square() * (1.0 + (launch_gain - 1.0) * launching.float())


def _axle_vs_shoulder(env):
    """(N, 4, 3) axle minus thigh-joint position in the base frame."""
    from mjlab.utils.lab_api.math import quat_apply_inverse
    robot = env.scene["robot"]
    cache = getattr(env, "_cpg_geom_ids", None)
    if cache is None:
        sites = robot.find_sites([f"{leg}_axle" for leg in LEGS], preserve_order=True)[0]
        bodies = robot.find_bodies([f"{leg}_thigh_link" for leg in LEGS], preserve_order=True)[0]
        cache = (sites, bodies)
        env._cpg_geom_ids = cache
    sites, bodies = cache
    data = robot.data
    delta_w = data.site_pos_w[:, sites] - data.body_link_pos_w[:, bodies]
    quat = data.root_link_quat_w.unsqueeze(1).expand(-1, 4, -1)
    return quat_apply_inverse(quat.reshape(-1, 4), delta_w.reshape(-1, 3)).reshape(-1, 4, 3)


def foot_under_shoulder(env, standing_gain=10.0):
    """Axle under its shoulder: fore-aft + lateral when standing (x standing_gain),
    lateral only while moving. Lateral reference: axle sits 0.046 m outboard of the thigh joint."""
    d = _axle_vs_shoulder(env)
    side = torch.tensor([1.0, -1.0, 1.0, -1.0], device=env.device)
    lateral = d[..., 1] - 0.04596966 * side
    stopped = torch.linalg.vector_norm(env.command_manager.get_command("twist"), dim=1) < 0.1
    lat = lateral.square().sum(dim=1)
    fore = d[..., 0].square().sum(dim=1)
    return torch.where(stopped, standing_gain * (fore + lat), lat)


def joint_speed_margin(env, margin=0.9):
    """Joint speed above `margin` x the measured zero-torque speed (24.3 / 12.15 rad/s)."""
    velocity = env.scene["robot"].data.joint_vel.reshape(-1, 4, 4)[:, :, :3]
    limits = torch.tensor([24.3, 24.3, 12.15], device=velocity.device)
    return (velocity.abs() / limits - margin).clamp(min=0.0, max=3.0).square().sum(dim=(1, 2))


def zero_stance(env):
    """Standing: joints at the (new, shoulder-aligned) default pose."""
    robot = env.scene["robot"]
    stopped = torch.linalg.vector_norm(env.command_manager.get_command("twist"), dim=1) < 0.1
    error = (robot.data.joint_pos - robot.data.default_joint_pos).reshape(-1, 4, 4)[:, :, :3]
    return error.square().sum(dim=(1, 2)) * stopped


# ---- gait gate (gallop-cpg v2): the oscillator, not the residuals, must drive a fast run --------
def _fast(env, v_on):
    return env.command_manager.get_command("twist")[:, 0] > v_on


def cpg_engagement(env, r_min=0.6, v_on=3.5):
    """Squared shortfall of each leg's stride amplitude r below r_min while the command is fast."""
    r = torch.stack([t.r for t in _cpg_terms(env)], dim=1)
    return (r_min - r).clamp(min=0.0).square().sum(dim=1) * _fast(env, v_on)


def residual_size(env):
    """Squared thigh/calf residual on top of the oscillator while moving."""
    res = torch.stack([t.res[:, 1:] for t in _cpg_terms(env)], dim=1)
    moving = torch.linalg.vector_norm(env.command_manager.get_command("twist")[:, :2], dim=1) > 0.5
    return res.square().sum(dim=(1, 2)) * moving


def phase_contact(env, v_on=3.5, sensor_name="wheels_ground_contact"):
    """Fraction of legs whose ground contact matches the oscillator phase (stance = sin theta < 0),
    while the command is fast and the oscillators are actually stepping (mean r > 0.3)."""
    legs = _cpg_terms(env)
    stance = torch.stack([torch.sin(t.theta) < 0 for t in legs], dim=1)
    found = env.scene[sensor_name].data.found > 0
    agree = (found == stance).float().mean(dim=1)
    stepping = torch.stack([t.r for t in legs], dim=1).mean(dim=1) > 0.3
    return agree * (_fast(env, v_on) & stepping)


def hard_stop_margin(env, margin=0.1):
    """Squared intrusion of leg joints into the last `margin` rad before their hard stops."""
    data = env.scene["robot"].data
    q = data.joint_pos.reshape(-1, 4, 4)[:, :, :3]
    lim = data.joint_pos_limits.reshape(-1, 4, 4, 2)[:, :, :3]
    inside = torch.minimum(q - lim[..., 0], lim[..., 1] - q)
    return (margin - inside).clamp(min=0.0).square().sum(dim=(1, 2))
