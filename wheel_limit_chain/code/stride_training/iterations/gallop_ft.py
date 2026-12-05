"""30 Nov: fine-tune of version 4's robust gallop (stride_robust, model_599) for safety at speed.
Off unless set (all STRIDE_W_* knobs):
  STRIDE_W_SPEED_MARGIN   weight of the existing joint_speed_margin term (stock -0.1): knee/hip speed above 0.9 x the
                          measured no-load speed (knee 12.15 rad/s) with STRIDE_BENCH_MOTOR=1
  STRIDE_W_NOSE_DOWN      nose-down pitch beyond 2 deg (+ commanded pitch): 50 e^2 + e, x3 while braking / accelerating
                          (|cmd - v| > 1 m/s) or in the first 3 s of a > 3 m/s dash
  STRIDE_W_NOSE_RATE      nose-down pitch rate squared
Same rule as the stride-hrl low level (iterations/hrl/rewards.py), copied so this tree stands alone."""
import math
import os

import torch


def nose_down(env, limit_deg=2.0, gain=3.0):
    g = env.scene["robot"].data.projected_gravity_b
    pitch = torch.asin(g[:, 0].clamp(-1.0, 1.0))
    pose = env.command_manager.get_command("base_pose")
    excess = (pitch - (math.radians(limit_deg) + pose[:, 1].abs())).clamp(min=0.0)
    cmd = env.command_manager.get_command("twist")[:, 0]
    vx = env.scene["robot"].data.root_link_lin_vel_b[:, 0]
    risky = ((env.episode_length_buf * env.step_dt < 3.0) & (cmd > 3.0)) | (cmd < vx - 1.0) | (cmd > vx + 1.0)
    return (excess.square() * 50.0 + excess) * (1.0 + (gain - 1.0) * risky.float())


def nose_rate(env):
    return env.scene["robot"].data.root_link_ang_vel_b[:, 1].clamp(min=0.0).square()


def apply(cfg, play=False):
    if play:
        return cfg
    from mjlab.managers import RewardTermCfg
    rw = cfg.rewards
    w = os.environ.get("STRIDE_W_SPEED_MARGIN")
    if w and "joint_speed_margin" in rw:
        rw["joint_speed_margin"].weight = float(w)
    for name, func in (("NOSE_DOWN", nose_down), ("NOSE_RATE", nose_rate)):
        w = float(os.environ.get(f"STRIDE_W_{name}", "0"))
        if w:
            rw[f"ft_{name.lower()}"] = RewardTermCfg(func=func, weight=w)
    return cfg
