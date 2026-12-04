"""Stiff-knee gait (18 Nov): swing the leg from the thigh (19 rad/s no-load) instead of the calf
(9.5 rad/s, the speed-limited motor). No-op unless XTS=1.

  knee_band    sum over 4 calves of clamp(|q - q_default| - XTS_BAND (0.25 rad), 0)^2   weight XTS_W_BAND  (-1.0)
  swing_share  mean over legs of |w_thigh| / (|w_thigh| + |w_calf| + 0.5), times forward progress,
               while moving: 1 = all swing from the thigh                               weight XTS_W_SHARE (2.0)
"""
import os

import torch
from mjlab.managers.scene_entity_config import SceneEntityCfg

_ROBOT = SceneEntityCfg("robot")
_LEGS = ("FL", "FR", "RL", "RR")


def _ids(env):
    p = getattr(env, "_xts", None)
    if p is None:
        a = env.scene[_ROBOT.name]
        p = {j: torch.tensor([a.find_joints(f"{l}_{j}_joint")[0][0] for l in _LEGS], device=env.device)
             for j in ("thigh", "calf")}
        env._xts = p
    return p


def knee_band(env, band: float = 0.25):
    """Calf angle outside +-band of its default (stance) angle, squared, summed."""
    d, c = env.scene[_ROBOT.name].data, _ids(env)["calf"]
    dev = (d.joint_pos[:, c] - d.default_joint_pos[:, c]).abs()
    return (dev - band).clamp(min=0.0).square().sum(dim=1)


def swing_share(env, command_name: str = "twist"):
    """Share of the leg's joint speed carried by the thigh, times progress (0 when standing)."""
    d, p = env.scene[_ROBOT.name].data, _ids(env)
    wt, wc = d.joint_vel[:, p["thigh"]].abs(), d.joint_vel[:, p["calf"]].abs()
    share = (wt / (wt + wc + 0.5)).mean(dim=1)
    cmd = env.command_manager.get_command(command_name)[:, 0]
    progress = (d.root_link_lin_vel_b[:, 0] / cmd.clamp(min=0.5)).clamp(0.0, 1.0)
    return share * progress * (cmd > 0.5).float()


def apply(cfg, play: bool = False):
    if os.environ.get("XTS", "0") != "1":
        return cfg
    from mjlab.managers import RewardTermCfg
    f = lambda k, v: float(os.environ.get(k, v))  # noqa: E731
    cfg.rewards["knee_band"] = RewardTermCfg(func=knee_band, weight=f("XTS_W_BAND", "-1.0"),
                                             params={"band": f("XTS_BAND", "0.25")})
    cfg.rewards["swing_share"] = RewardTermCfg(func=swing_share, weight=f("XTS_W_SHARE", "2.0"))
    return cfg
