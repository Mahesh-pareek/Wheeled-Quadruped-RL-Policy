"""Reward, observation and termination terms for the sprint tasks.

Weights live in ``config/dhav1w/sprint_env_cfg.py``. mjlab multiplies every reward
term by dt, so a weight is per second and a one-off event of size X needs X / dt.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch
from mjlab.managers.scene_entity_config import SceneEntityCfg
from mjlab.utils.lab_api.math import quat_apply_inverse

from . import go2_parity_rewards as gpr
from . import rewards as xr

if TYPE_CHECKING:
    from mjlab.envs import ManagerBasedRlEnv

_ROBOT = SceneEntityCfg("robot")
_SIDES = (("FL", "RL"), ("FR", "RR"))
_WHEEL_RADIUS = 0.086
_LINK_RADIUS = 0.02
NOMINAL_MASS_KG = 22.914


# ---- self-contact ---------------------------------------------------------
def self_contact_found(env: "ManagerBasedRlEnv", sensor_name: str = "self_contact") -> torch.Tensor:
    """True where any robot-robot contact exists at the end of the control step.

    Uses ``found``, not force: with the same subtree on both sides of the sensor,
    ``force_history`` stays 0 during a real contact (measured on MJWarp, CPU). A
    contact that starts and ends within one 20 ms control step is missed here.
    The evaluator's ``SelfContactProbe`` checks every physics step.
    """
    return (env.scene[sensor_name].data.found > 0).any(dim=1)


def self_contact(env: "ManagerBasedRlEnv", sensor_name: str = "self_contact") -> torch.Tensor:
    return self_contact_found(env, sensor_name).float()


def self_contact_termination(env: "ManagerBasedRlEnv", sensor_name: str = "self_contact") -> torch.Tensor:
    return self_contact_found(env, sensor_name)


def _segment_distance(p1, q1, p2, q2) -> torch.Tensor:
    """Distance between batches of 3-D segments."""
    u, v, w = q1 - p1, q2 - p2, p1 - p2
    a = (u * u).sum(-1).clamp(min=1e-9)
    b = (u * v).sum(-1)
    c = (v * v).sum(-1).clamp(min=1e-9)
    d = (u * w).sum(-1)
    e = (v * w).sum(-1)
    denom = (a * c - b * b).clamp(min=1e-9)
    s = ((b * e - c * d) / denom).clamp(0.0, 1.0)
    t = ((b * s + e) / c).clamp(0.0, 1.0)
    s = ((b * t - d) / a).clamp(0.0, 1.0)
    return torch.norm(w + s.unsqueeze(-1) * u - t.unsqueeze(-1) * v, dim=-1)


def _point_segment_distance(point, a, b) -> torch.Tensor:
    return _segment_distance(a, b, point, point)


def _leg_points(env: "ManagerBasedRlEnv"):
    """World positions ``[B, 4, 3]`` of thigh origin, calf origin and wheel centre."""
    robot = env.scene["robot"]
    ids = getattr(env, "_xt_leg_body_ids", None)
    if ids is None:
        legs = ("FL", "FR", "RL", "RR")
        ids = tuple(
            robot.find_bodies([f"{leg}{suffix}" for leg in legs], preserve_order=True)[0]
            for suffix in ("_thigh_link", "_calf_link", "_wheel")
        )
        env._xt_leg_body_ids = ids
    pos = robot.data.body_link_pos_w
    return tuple(pos[:, i] for i in ids)


def same_side_margin(env: "ManagerBasedRlEnv") -> torch.Tensor:
    """Smallest same-side clearance in metres, from frame origins and wheel spheres."""
    thigh, calf, wheel = _leg_points(env)
    best = None
    for front, rear in ((0, 2), (1, 3)):
        ft, fc, fw = thigh[:, front], calf[:, front], wheel[:, front]
        rt, rc, rw = thigh[:, rear], calf[:, rear], wheel[:, rear]
        links = 2.0 * _LINK_RADIUS
        wheel_link = _WHEEL_RADIUS + _LINK_RADIUS
        gaps = (
            torch.norm(fw - rw, dim=-1) - 2.0 * _WHEEL_RADIUS,
            _segment_distance(fc, fw, rt, rc) - links,
            _segment_distance(fc, fw, rc, rw) - links,
            _segment_distance(ft, fc, rc, rw) - links,
            _point_segment_distance(rw, fc, fw) - wheel_link,
            _point_segment_distance(fw, rc, rw) - wheel_link,
            _point_segment_distance(rw, ft, fc) - wheel_link,
            _point_segment_distance(fw, rt, rc) - wheel_link,
        )
        side = torch.stack(gaps, dim=0).amin(dim=0)
        best = side if best is None else torch.minimum(best, side)
    return best


def same_side_clearance(env: "ManagerBasedRlEnv", margin: float = 0.03) -> torch.Tensor:
    """Grows as same-side parts come within ``margin``, giving a signal before impact."""
    return torch.square(((margin - same_side_margin(env)) / margin).clamp(0.0, 1.0))


def leg_order(env: "ManagerBasedRlEnv", threshold: float = 0.02) -> torch.Tensor:
    """1 once a front wheel nears or passes its rear wheel in the body frame.

    A plain gap grows again after the legs cross, so distance alone has a false
    safe region. This term keeps the sign.
    """
    robot = env.scene["robot"]
    _, _, wheel = _leg_points(env)
    quat = robot.data.root_link_quat_w
    hit = None
    for front, rear in ((0, 2), (1, 3)):
        order = quat_apply_inverse(quat, wheel[:, front] - wheel[:, rear])[:, 0]
        side = order - 2.0 * _WHEEL_RADIUS < threshold
        hit = side if hit is None else hit | side
    return hit.float()


# ---- speed -----------------------------------------------------------------
def capped_progress(
    env: "ManagerBasedRlEnv",
    command_name: str,
    v_limit: float = 3.6,
    command_threshold: float = 0.1,
) -> torch.Tensor:
    """``directional_progress``'s anti-farming ledger, limited per env by the command.

    The limit closes the overspeed exploit: running far above a slow command earns
    no more than tracking it.
    """
    rate = gpr.directional_progress(
        env, command_name, command_threshold=command_threshold, max_progress_rate=1.0e6
    )
    cmd_norm = torch.norm(env.command_manager.get_command(command_name)[:, :2], dim=1)
    return torch.minimum(rate, (1.05 * cmd_norm).clamp(max=v_limit))


# ---- safety, stability and efficiency --------------------------------------
def termination_event(env: "ManagerBasedRlEnv") -> torch.Tensor:
    """1 on a real failure, not a time-out. The weight is per event divided by dt."""
    return env.termination_manager.terminated.float()


def _on_rough(env: "ManagerBasedRlEnv") -> torch.Tensor:
    """True for envs in a non-flat column. Column 0 is flat by construction."""
    terrain = env.scene.terrain
    types = getattr(terrain, "terrain_types", None)
    if types is None:
        return torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
    return types != 0


def lin_vel_z_terrain_scaled(env: "ManagerBasedRlEnv", rough_scale: float = 0.5) -> torch.Tensor:
    return gpr.lin_vel_z_l2(env) * torch.where(_on_rough(env), rough_scale, 1.0)


def wheel_air_dwell_terrain_scaled(env: "ManagerBasedRlEnv", rough_scale: float = 0.2, **params) -> torch.Tensor:
    return xr.wheel_air_dwell(env, **params) * torch.where(_on_rough(env), rough_scale, 1.0)


def leg_power_per_distance(
    env: "ManagerBasedRlEnv",
    asset_cfg: SceneEntityCfg = _ROBOT,
    mass: float = NOMINAL_MASS_KG,
    v_floor: float = 0.5,
) -> torch.Tensor:
    """Leg-only cost of transport. Wheel power is fixed by the plant, so it is excluded."""
    robot = env.scene[asset_cfg.name]
    tau = robot.data.qfrc_actuator[:, asset_cfg.joint_ids]
    dq = robot.data.joint_vel[:, asset_cfg.joint_ids]
    power = (tau * dq).abs().sum(dim=1)
    speed = torch.norm(robot.data.root_link_lin_vel_b[:, :2], dim=1).clamp(min=v_floor)
    return power / (mass * 9.81 * speed)


# ---- critic-only observations ----------------------------------------------
def rolling_resistance_obs(env: "ManagerBasedRlEnv") -> torch.Tensor:
    crr = getattr(env, "_xt_crr", None)
    if crr is None:
        return torch.zeros(env.num_envs, 1, device=env.device)
    return crr.unsqueeze(1)


def wheel_friction_obs(env: "ManagerBasedRlEnv", wheel_cfg: SceneEntityCfg) -> torch.Tensor:
    robot = env.scene[wheel_cfg.name]
    geom_ids = robot.indexing.geom_ids[wheel_cfg.geom_ids]
    friction = env.sim.model.geom_friction
    return friction[:, geom_ids, 0].mean(dim=1, keepdim=True)


def self_contact_obs(env: "ManagerBasedRlEnv", sensor_name: str = "self_contact") -> torch.Tensor:
    return self_contact(env, sensor_name).unsqueeze(1)


def clearance_obs(env: "ManagerBasedRlEnv") -> torch.Tensor:
    return same_side_margin(env).clamp(-0.2, 0.5).unsqueeze(1)
