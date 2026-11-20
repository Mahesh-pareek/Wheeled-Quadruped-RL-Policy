"""Knee-fold margin (tried, not used by the final policy), a calf-only joint-angle penalty (off unless XTK_W is set).

Cause: hip_calf self-contact (same leg, calf folded towards the -2.80 rad stop after shoves / under load)
is it21b's largest L1 contact type. The hip-calf gap depends on q_calf alone, so a margin on q_calf is
exactly that clearance pair. The recipe's existing limit_joint_pos term (all hip/thigh/calf joints,
weight -5) starts only at -2.62 rad (soft factor 0.9 + 5 % margin) and gives about -0.9 per step at
the stop, which did not keep the knee away from it.

  knee_margin = sum over the 4 calves of clamp((XTK_Q - q_calf) / XTK_SCALE, 0, XTK_CAP)
  XTK_W      weight (A1: -1.0)
  XTK_Q      start angle [rad], default -2.55 (clean it21b traces: < 2 % of ticks below it)
  XTK_SCALE  rad per unit, default 0.1
  XTK_CAP    per-calf cap, default 1.0  -> worst case 4 units/step = XTK_W * 4 (cf. self_clearance cap 3/pair)
"""
import os

import torch

E = os.environ.get
W = float(E("XTK_W", "0"))
Q = float(E("XTK_Q", "-2.55"))
SCALE = float(E("XTK_SCALE", "0.1"))
CAP = float(E("XTK_CAP", "1.0"))


def knee_margin(env, q_start: float = Q, scale: float = SCALE, cap: float = CAP):
    robot = env.scene["robot"]
    ids = getattr(env, "_xtk_ids", None)
    if ids is None:
        ids, _ = robot.find_joints([".*_calf_joint"], preserve_order=True)
        ids = env._xtk_ids = torch.as_tensor(ids, device=env.device)
    q = robot.data.joint_pos[:, ids]
    return ((q_start - q) / scale).clamp(min=0.0, max=cap).sum(-1)


def apply(cfg, play: bool = False):
    if not W or play:
        return cfg
    from mjlab.managers import RewardTermCfg
    cfg.rewards["knee_margin"] = RewardTermCfg(func=knee_margin, weight=W, params={})
    return cfg
