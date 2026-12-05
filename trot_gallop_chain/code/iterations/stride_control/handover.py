"""Slow-net -> gallop handover net (29 Nov, user: "train a handover network between 4.5 to 5 that smoothly switches
between stride and gallop"; chosen seam: slow net -> gallop, the one at 4.5-5 m/s in the slow-to-5 build).

STRIDE_HANDOVER=1 (training only):
  * forward commands STRIDE_HO_VX lo:hi (default 3.5:5.5), sideways +-0.3, turn +-0.5, resampled every 2-4 s, so a
    command crosses the 4.5-5.0 band up and down inside an episode;
  * a share STRIDE_HO_START (default 0.8) of episodes starts the way the build hands over: already rolling forward at
    U(STRIDE_HO_V0 lo:hi, default 4.0:5.2) m/s in the slow net's cruise posture (measured from slow_calm at 3 m/s:
    hips 0.21-0.29 rad inward, thighs ~1.05, calves ~-1.23, +-0.08 rad noise), wheels spinning at v / 0.086 rad/s
    (no slip), all four wheels on the ground. The rest start as stock (standing).
  * STRIDE_HO_W_RATE (default -0.02) extra weight on the squared action change: the handover should not jerk.
The reset term is appended after the stock resets, so it overrides their base velocity and joint state.
"""
import os

import torch
from mjlab.managers import EventTermCfg, RewardTermCfg

E = os.environ.get
LEGS = ("FL", "FR", "RL", "RR")
WHEEL_R = 0.086
# slow_calm cruise at 3 m/s (sim2sim, after 4 s): hip (left -, right +), thigh, calf
CRUISE = {"FL": (-0.21, 1.03, -1.30), "FR": (0.25, 1.04, -1.27), "RL": (-0.29, 1.10, -1.23), "RR": (0.27, 1.09, -1.14)}


def _rng(name, default):
    lo, hi = (float(x) for x in E(name, default).split(":"))
    return lo, hi


def rolling_start(env, env_ids, share: float = 0.8, v0=(4.0, 5.2), noise: float = 0.08):
    if env_ids is None or len(env_ids) == 0:
        return
    robot = env.scene["robot"]
    ids = getattr(env, "_ho_ids", None)
    if ids is None:
        legs = [robot.find_joints([f"{l}_{j}_joint" for j in ("hip", "thigh", "calf")], preserve_order=True)[0] for l in LEGS]
        wheels = robot.find_joints([f"{l}_wheel_joint" for l in LEGS], preserve_order=True)[0]
        ids = env._ho_ids = (torch.as_tensor(sum(legs, []), device=env.device), torch.as_tensor(wheels, device=env.device))
        env._ho_pose = torch.tensor([x for l in LEGS for x in CRUISE[l]], device=env.device)
    leg_ids, wheel_ids = ids
    pick = env_ids[torch.rand(len(env_ids), device=env.device) < share]
    n = len(pick)
    if n == 0:
        return
    v = torch.empty(n, device=env.device).uniform_(*v0)
    q = robot.data.joint_pos[pick].clone()
    dq = torch.zeros_like(q)
    q[:, leg_ids] = env._ho_pose + torch.empty(n, len(leg_ids), device=env.device).uniform_(-noise, noise)
    dq[:, wheel_ids] = (v / WHEEL_R).unsqueeze(1)
    lim = robot.data.soft_joint_pos_limits[pick]
    q = torch.maximum(torch.minimum(q, lim[..., 1]), lim[..., 0])
    robot.write_joint_state_to_sim(q, dq, env_ids=pick)
    pos = robot.data.root_link_pos_w[pick].clone()
    quat = robot.data.root_link_quat_w[pick].clone()
    from mjlab.utils.lab_api.math import quat_apply
    lin_b = torch.zeros(n, 3, device=env.device)
    lin_b[:, 0] = v
    lin_w = quat_apply(quat, lin_b)
    ang_b = torch.zeros(n, 3, device=env.device)
    robot.write_root_state_to_sim(torch.cat([pos, quat, lin_w, ang_b], -1), pick)


def action_jerk(env):
    a = env.action_manager.action
    p = env.action_manager.prev_action
    return torch.square(a - p).sum(-1)


def apply(cfg):
    if E("STRIDE_HANDOVER", "0") != "1":
        return cfg
    tw = cfg.commands["twist"]
    tw.ranges.lin_vel_x = _rng("STRIDE_HO_VX", "3.5:5.5")
    tw.ranges.lin_vel_y = (-0.3, 0.3)
    tw.ranges.ang_vel_z = (-0.5, 0.5)
    tw.resampling_time_range = (2.0, 4.0)
    for k in ("rel_standing_envs", "rel_lowspeed_envs", "rel_atcap_envs", "rel_probe_envs", "rel_forward_envs", "rel_heading_envs"):
        if hasattr(tw, k):
            setattr(tw, k, 0.0)
    cfg.events["ho_rolling_start"] = EventTermCfg(func=rolling_start, mode="reset", params={
        "share": float(E("STRIDE_HO_START", "0.8")), "v0": _rng("STRIDE_HO_V0", "4.0:5.2")})
    w = float(E("STRIDE_HO_W_RATE", "-0.02"))
    if w:
        cfg.rewards["ho_action_jerk"] = RewardTermCfg(func=action_jerk, weight=w, params={})
    print(f"[handover] vx {tw.ranges.lin_vel_x}, rolling start {E('STRIDE_HO_START', '0.8')} at {E('STRIDE_HO_V0', '4.0:5.2')} m/s, "
          f"action jerk {w}", flush=True)
    return cfg
