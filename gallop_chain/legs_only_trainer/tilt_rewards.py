"""Tilt barrier: ignore normal wobble, price tilt that nears the fall angle."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch
from mjlab.managers.scene_entity_config import SceneEntityCfg

if TYPE_CHECKING:
    from mjlab.envs import ManagerBasedRlEnv

_ROBOT = SceneEntityCfg("robot")


def tilt_barrier(
    env: "ManagerBasedRlEnv",
    soft_deg: float = 12.0,     # below this: no penalty at all (normal wobble)
    fall_deg: float = 20.0,     # penalty = 1 here
    cap: float = 4.0,           # bound the square so a fallen robot can't dominate the return
    asset_cfg: SceneEntityCfg = _ROBOT,
) -> torch.Tensor:
    """((tilt - soft) / (fall - soft))^2 above soft_deg, 0 below.

    tilt = angle between the trunk's up axis and world up, from gravity in the body
    frame: upright => projected_gravity_b = (0, 0, -1), so cos(tilt) = -g_z.
    Covers roll and pitch together, whichever direction the body leans.
    """
    asset = env.scene[asset_cfg.name]
    cos_t = (-asset.data.projected_gravity_b[:, 2]).clamp(-1.0, 1.0)
    tilt = torch.acos(cos_t)                                   # [rad], one per env
    soft, fall = math.radians(soft_deg), math.radians(fall_deg)
    x = (tilt - soft) / (fall - soft)                          # 0 at soft, 1 at fall
    return x.clamp(min=0.0).square().clamp(max=cap)
