"""Ported from the slow tree 30 Nov for the gallop chain. 29 Nov (user: "make sure there is no weird dive or the knees coming too close to the ground"): posture guard for
the wheel-only slow net. Three penalties, each zero in normal driving (stand pose: knees 0.25-0.28 m above their wheel's
contact point, body 0.44 m), all off unless their weight is set.

  knee_floor  = sum over the 4 legs of clamp((XTP_KNEE_MIN - gap) / 0.05, 0, 2)^2, gap = knee (calf_link origin) height
                above the bottom of the same leg's wheel (terrain-independent: the wheel is on the ground)
  pitch_dive  = clamp((|pitch| - XTP_PITCH_DEG) / 10 deg, 0, 2)^2, pitch from the projected gravity
  body_floor  = clamp((XTP_HMIN - h) / 0.05, 0, 2)^2, h = body height above the mean wheel bottom
  XTP_W_KNEE (-2), XTP_KNEE_MIN 0.15 m;  XTP_W_PITCH (-2), XTP_PITCH_DEG 10;  XTP_W_HFLOOR (-2), XTP_HMIN 0.34 m
  hip_tuck    (29 Nov, user: "too much tuck in at 3 m/s") = sum over the 4 hips of clamp((inward - XTP_TUCK_DEG) / 5 deg, 0, 3)^2,
                inward = hip side angle towards the body (left legs -q, right legs +q, checked on dhav1w.xml), only in envs without a
                sideways command (|vy cmd| < 0.1; sidestepping needs the hips). Both slow nets tuck 14-16 deg at 3 m/s.
  XTP_W_TUCK (-1), XTP_TUCK_DEG 5
"""
import math
import os

import torch

E = os.environ.get
W_KNEE = float(E("XTP_W_KNEE", "0"))
KNEE_MIN = float(E("XTP_KNEE_MIN", "0.15"))
W_PITCH = float(E("XTP_W_PITCH", "0"))
PITCH_DEG = float(E("XTP_PITCH_DEG", "10"))
W_HFLOOR = float(E("XTP_W_HFLOOR", "0"))
HMIN = float(E("XTP_HMIN", "0.34"))
W_TUCK = float(E("XTP_W_TUCK", "0"))
TUCK_DEG = float(E("XTP_TUCK_DEG", "5"))
WHEEL_R = 0.086
LEGS = ("FL", "FR", "RL", "RR")


def _ids(env):
    ids = getattr(env, "_xtp_ids", None)
    if ids is None:
        robot = env.scene["robot"]
        k, _ = robot.find_bodies([f"{l}_calf_link" for l in LEGS], preserve_order=True)
        w, _ = robot.find_bodies([f"{l}_wheel" for l in LEGS], preserve_order=True)
        ids = env._xtp_ids = (torch.as_tensor(k, device=env.device), torch.as_tensor(w, device=env.device))
    return ids


def knee_floor(env, knee_min: float = KNEE_MIN):
    k, w = _ids(env)
    z = env.scene["robot"].data.body_link_pos_w[..., 2]
    gap = z[:, k] - (z[:, w] - WHEEL_R)
    return torch.square(((knee_min - gap) / 0.05).clamp(min=0.0, max=2.0)).sum(-1)


def pitch_dive(env, pitch_deg: float = PITCH_DEG):
    g = env.scene["robot"].data.projected_gravity_b
    pitch = torch.asin(g[:, 0].clamp(-1.0, 1.0)).abs()
    return torch.square(((pitch - math.radians(pitch_deg)) / math.radians(10.0)).clamp(min=0.0, max=2.0))


def body_floor(env, hmin: float = HMIN):
    _, w = _ids(env)
    d = env.scene["robot"].data
    h = d.root_link_pos_w[:, 2] - (d.body_link_pos_w[:, w, 2] - WHEEL_R).mean(-1)
    return torch.square(((hmin - h) / 0.05).clamp(min=0.0, max=2.0))


def hip_tuck(env, tuck_deg: float = TUCK_DEG):
    ids = getattr(env, "_xtp_hips", None)
    if ids is None:
        robot = env.scene["robot"]
        h, _ = robot.find_joints([f"{l}_hip_joint" for l in LEGS], preserve_order=True)
        ids = env._xtp_hips = torch.as_tensor(h, device=env.device)
        env._xtp_side = torch.tensor([-1.0, 1.0, -1.0, 1.0], device=env.device)   # FL, FR, RL, RR: + = inward
    d = env.scene["robot"].data
    inward = torch.rad2deg((d.joint_pos[:, ids] - d.default_joint_pos[:, ids]) * env._xtp_side)
    pen = torch.square(((inward - tuck_deg) / 5.0).clamp(min=0.0, max=3.0)).sum(-1)
    vy = env.command_manager.get_command("twist")[:, 1].abs()
    return pen * (vy < 0.1).float()


def apply(cfg, play: bool = False):
    if play:
        return cfg
    from mjlab.managers import RewardTermCfg
    for name, func, w in (("xtp_knee_floor", knee_floor, W_KNEE), ("xtp_pitch_dive", pitch_dive, W_PITCH),
                          ("xtp_body_floor", body_floor, W_HFLOOR), ("xtp_hip_tuck", hip_tuck, W_TUCK)):
        if w:
            cfg.rewards[name] = RewardTermCfg(func=func, weight=w, params={})
            print(f"[posture_guard] {name} weight {w}", flush=True)
    return cfg
