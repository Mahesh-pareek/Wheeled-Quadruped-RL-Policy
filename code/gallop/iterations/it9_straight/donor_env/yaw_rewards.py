"""Yaw-control reward terms for the legs-only task.

Why these exist
---------------
Measured on the finished policies (flat ground, commanded yaw rate 0, forward
command 2-6 m/s), every policy gains heading it was never asked for:
  * v5lim drifts one way at EVERY speed: mean yaw rate +0.04 .. +0.13 rad/s, i.e.
    +14 .. +42 degrees over the 5.5 s measured window (+28 deg in 4.5 s on rough ground);
  * v4 / v4hi have ~0 mean but weave hard (yaw RMS error 1.4-1.6 rad/s).
The shared reward set has `track_ang_vel_z` (an exp kernel) but nothing that prices
uncommanded yaw directly, and no left/right symmetry term at all.

The shared `joint_mirror` cannot be used for the hips: it penalises (L - R)^2, but
left and right hip ABDUCTION have opposite signs for a symmetric stance, so the
symmetric pose is L + R = 0 (paper Table I: "Abad mirror (theta_L + theta_R)^2").
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from mjlab.managers.scene_entity_config import SceneEntityCfg

if TYPE_CHECKING:
    from mjlab.envs import ManagerBasedRlEnv

_ROBOT = SceneEntityCfg("robot")

# (left, right) hip-abduction joints that should mirror each other.
_HIP_PAIRS = (("FL_hip_joint", "FR_hip_joint"), ("RL_hip_joint", "RR_hip_joint"))


def yaw_rate_l2(env: "ManagerBasedRlEnv", asset_cfg: SceneEntityCfg = _ROBOT) -> torch.Tensor:
    """w_z^2 of the base, body frame.  Paper Table I "Yaw rate" (Stage 2: -0.5).

    Ungated: it also taxes commanded turns, which `track_ang_vel_z` pays back, so
    it only needs to stay small relative to that term.
    """
    asset = env.scene[asset_cfg.name]
    return torch.square(asset.data.root_link_ang_vel_b[:, 2])


def yaw_hold(
    env: "ManagerBasedRlEnv",
    command_name: str,
    yaw_cmd_threshold: float = 0.1,
    speed_threshold: float = 0.5,
    asset_cfg: SceneEntityCfg = _ROBOT,
) -> torch.Tensor:
    """|w_z| while driving FORWARD with NO yaw command -- the 100 m dash case.

    Gated to |cmd_wz| < threshold and |cmd_vx| > speed_threshold, so it never fights a
    commanded turn and never acts while standing.  Linear (L1), not squared: a
    squared term is nearly flat for a 0.1 rad/s bias (0.01) and so would not move
    the policy, while L1 prices the bias and the weaving at the same rate.
    """
    asset = env.scene[asset_cfg.name]
    cmd = env.command_manager.get_command(command_name)         # [B, 3]  vx, vy, wz
    gate = (cmd[:, 2].abs() < yaw_cmd_threshold) & (cmd[:, 0].abs() > speed_threshold)
    return asset.data.root_link_ang_vel_b[:, 2].abs() * gate.float()


def abad_mirror(
    env: "ManagerBasedRlEnv",
    asset_cfg: SceneEntityCfg = _ROBOT,
) -> torch.Tensor:
    """sum over hip pairs of (theta_L + theta_R)^2.  Paper Table I (Stage 2: -0.5)."""
    asset = env.scene[asset_cfg.name]
    cache = getattr(env, "_xt_abad_mirror_cache", None)
    if cache is None:
        cache = [[asset.find_joints(n)[0] for n in pair] for pair in _HIP_PAIRS]
        env._xt_abad_mirror_cache = cache
    q = asset.data.joint_pos
    out = torch.zeros(env.num_envs, device=env.device)
    for left, right in cache:
        out = out + torch.sum(torch.square(q[:, left] + q[:, right]), dim=-1)
    return out


# ---------------------------------------------------------------------------
# v7: COMMAND-RELATIVE variants (selected by LEGS_YAW_REL=1; the functions above are
# left untouched so the v6 runs, which import this file when they start, keep their
# exact behaviour).
#
# The v6 terms measure yaw from ZERO.  `yaw_rate_l2` is also ungated, so it charges
# every commanded turn -- and the graded v6 policy ignored every turn and sidestep
# command (0.01-0.03 rad/s achieved for 0.5-1.0 commanded).  Measuring from the
# command charges only UNCOMMANDED yaw, i.e. the drift, and never a requested turn.
# ---------------------------------------------------------------------------

def yaw_rate_rel_l2(
    env: "ManagerBasedRlEnv", command_name: str, asset_cfg: SceneEntityCfg = _ROBOT
) -> torch.Tensor:
    """(w_z - cmd_wz)^2, body frame.  Zero whenever the robot turns exactly as asked."""
    asset = env.scene[asset_cfg.name]
    cmd = env.command_manager.get_command(command_name)
    return torch.square(asset.data.root_link_ang_vel_b[:, 2] - cmd[:, 2])


def yaw_hold_rel(
    env: "ManagerBasedRlEnv",
    command_name: str,
    speed_threshold: float = 0.5,
    asset_cfg: SceneEntityCfg = _ROBOT,
) -> torch.Tensor:
    """|w_z - cmd_wz| while driving forward.  No yaw-command gate is needed any more:
    an on-command turn already scores zero.  Still off while standing (|cmd_vx| small),
    where the stance terms own the behaviour."""
    asset = env.scene[asset_cfg.name]
    cmd = env.command_manager.get_command(command_name)
    gate = (cmd[:, 0].abs() > speed_threshold).float()
    return (asset.data.root_link_ang_vel_b[:, 2] - cmd[:, 2]).abs() * gate
