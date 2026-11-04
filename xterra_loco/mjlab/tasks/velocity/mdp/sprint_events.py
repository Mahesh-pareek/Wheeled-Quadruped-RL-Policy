"""Rolling resistance for the sprint tasks.

The evaluator's wheel contact shows a rolling coefficient of about 0.115, while the
training contact has none. This applies the missing drag as a joint torque, so it
needs no change to the wheel joint constants or the MJCF.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch
from mjlab.managers.scene_entity_config import SceneEntityCfg

if TYPE_CHECKING:
    from mjlab.envs import ManagerBasedRlEnv

_WHEEL_RADIUS = 0.086


def _crr_buffer(env: "ManagerBasedRlEnv") -> torch.Tensor:
    crr = getattr(env, "_xt_crr", None)
    if crr is None:
        crr = torch.zeros(env.num_envs, device=env.device)
        env._xt_crr = crr
    return crr


def sample_rolling_resistance(
    env: "ManagerBasedRlEnv",
    env_ids: torch.Tensor | None,
    crr_range: tuple[float, float] = (0.02, 0.12),
    tail_prob: float = 0.0,
    tail_max: float = 0.25,
) -> None:
    """Draw each env's coefficient, once per episode."""
    crr = _crr_buffer(env)
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    n = env_ids.numel()
    low, high = crr_range
    value = low + torch.rand(n, device=env.device) * (high - low)
    if tail_prob > 0.0:
        tail = torch.rand(n, device=env.device) < tail_prob
        draw = high + torch.rand(n, device=env.device) * (tail_max - high)
        value = torch.where(tail, draw, value)
    crr[env_ids] = value


def rolling_resistance_torque(
    env: "ManagerBasedRlEnv",
    env_ids: torch.Tensor | None,
    wheel_cfg: SceneEntityCfg,
    sensor_name: str = "wheels_ground_contact",
    omega_smooth: float = 1.0,
) -> None:
    """``tau = -Crr * Fz * r * tanh(omega / omega_smooth)`` on each wheel, every step."""
    del env_ids  # Step events always cover every env.
    robot = env.scene[wheel_cfg.name]
    joint_ids = wheel_cfg.joint_ids
    dof_ids = robot.indexing.joint_v_adr[joint_ids]
    normal = torch.abs(env.scene[sensor_name].data.force[..., 2])
    omega = robot.data.joint_vel[:, joint_ids]
    crr = _crr_buffer(env).unsqueeze(1)
    tau = -crr * normal * _WHEEL_RADIUS * torch.tanh(omega / omega_smooth)
    env.sim.data.qfrc_applied[:, dof_ids] = tau
