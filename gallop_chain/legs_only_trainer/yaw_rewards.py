"""Yaw terms: price yaw the robot was not asked for, and left/right hip asymmetry."""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch
from mjlab.managers.scene_entity_config import SceneEntityCfg

if TYPE_CHECKING:
    from mjlab.envs import ManagerBasedRlEnv

_ROBOT = SceneEntityCfg("robot")
_HIP_PAIRS = (("FL_hip_joint", "FR_hip_joint"), ("RL_hip_joint", "RR_hip_joint"))


def abad_mirror(env: "ManagerBasedRlEnv", asset_cfg: SceneEntityCfg = _ROBOT) -> torch.Tensor:
    """sum over hip pairs of (theta_L + theta_R)^2; symmetric stance has L = -R."""
    asset = env.scene[asset_cfg.name]
    ids = getattr(env, "_xt_abad_mirror_ids", None)
    if ids is None:                                                # look joints up once
        ids = [[asset.find_joints(n)[0] for n in pair] for pair in _HIP_PAIRS]
        env._xt_abad_mirror_ids = ids
    q = asset.data.joint_pos
    out = torch.zeros(env.num_envs, device=env.device)
    for left, right in ids:
        out = out + torch.sum(torch.square(q[:, left] + q[:, right]), dim=-1)
    return out


def yaw_rate_rel_l2(env, command_name: str, asset_cfg: SceneEntityCfg = _ROBOT):
    """(w_z - cmd_wz)^2, body frame. Zero when the robot turns exactly as asked."""
    asset = env.scene[asset_cfg.name]
    cmd = env.command_manager.get_command(command_name)
    return torch.square(asset.data.root_link_ang_vel_b[:, 2] - cmd[:, 2])


def yaw_hold_rel(env, command_name: str, speed_threshold: float = 0.5,
                 asset_cfg: SceneEntityCfg = _ROBOT):
    """|w_z - cmd_wz| while driving forward; L1 so a small steady drift still costs."""
    asset = env.scene[asset_cfg.name]
    cmd = env.command_manager.get_command(command_name)
    gate = (cmd[:, 0].abs() > speed_threshold).float()
    return (asset.data.root_link_ang_vel_b[:, 2] - cmd[:, 2]).abs() * gate
