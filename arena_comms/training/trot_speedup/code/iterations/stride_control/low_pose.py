"""Gallop pose below 4 m/s (29 Nov, user: "fine tune the gallop chain for its weird poses under 4").

Measured on the shipped gallop (flat, sim2sim, cmd 3 m/s, mean after 4 s), against the stand pose (thigh 0.65, calf -1.44):
front thighs 0.41-0.45 (-0.22), front calves -1.66..-1.75 (-0.3), rear thighs 0.80 / 1.08 (+0.15 / +0.43, left != right),
rear calves -1.25..-1.32; body 0.41 m (stand 0.44), +5.5 deg nose-up.

STRIDE_LOWPOSE_W=<w> (training only, 0 = off) adds
  low_pose = gate(cmd) * sum over the 8 thigh / calf joints of clamp((|q - q_stand| - STRIDE_LOWPOSE_BAND) / 0.1 rad, 0, 3)^2
           + gate(cmd) * sum over the 4 left/right pairs (front/rear thigh, calf) of ((q_L - q_R) / 0.1 rad)^2 clamped to 9
  gate = 1 for a forward command <= STRIDE_LOWPOSE_V (default 4.0), fading to 0 by V + 0.5; legs free above.
STRIDE_LOWPOSE_BAND default 0.15 rad.
"""
import os

import torch
from mjlab.managers import RewardTermCfg

E = os.environ.get
LEGS = ("FL", "FR", "RL", "RR")


def low_pose(env, v0: float = 4.0, band: float = 0.15):
    robot = env.scene["robot"]
    ids = getattr(env, "_lp_ids", None)
    if ids is None:
        names = [f"{l}_{j}_joint" for l in LEGS for j in ("thigh", "calf")]
        ids = env._lp_ids = torch.as_tensor(robot.find_joints(names, preserve_order=True)[0], device=env.device)
    q = robot.data.joint_pos[:, ids]
    d = robot.data.default_joint_pos[:, ids]
    dev = torch.square((((q - d).abs() - band) / 0.1).clamp(min=0.0, max=3.0)).sum(-1)
    qq = q.view(-1, 4, 2)                                    # FL, FR, RL, RR x (thigh, calf)
    pair = torch.square((qq[:, 0::2] - qq[:, 1::2]) / 0.1).clamp(max=9.0).sum((-1, -2))
    cmd = env.command_manager.get_command("twist")[:, 0]
    gate = (1.0 - (cmd.abs() - v0) / 0.5).clamp(0.0, 1.0)
    return gate * (dev + pair)


def apply(cfg):
    w = float(E("STRIDE_LOWPOSE_W", "0"))
    if not w:
        return cfg
    v0 = float(E("STRIDE_LOWPOSE_V", "4.0")); band = float(E("STRIDE_LOWPOSE_BAND", "0.15"))
    cfg.rewards["low_pose"] = RewardTermCfg(func=low_pose, weight=w, params={"v0": v0, "band": band})
    print(f"[low_pose] weight {w}, below {v0} m/s (fade +0.5), band {band} rad", flush=True)
    return cfg
