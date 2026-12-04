"""Gallop edits + v6w5 yaw fix for every chain stage (copied from the rewrite's legs_only
pair_rewards.py / yaw_rewards.py). No-op unless the XTG_* knobs are set.

  XTG_GALLOP=1   pair_similarity (XTG_W_PAIR 0.5) + gallop_gap (XTG_W_GALLOP 2.0, 40 ms);
                 drops flat_orientation, ang_vel_xy, lin_vel_z (no tilt / wobble terms)
  XTG_YAW=1      abad_mirror -0.5, yaw_rate_rel -0.5, yaw_hold_rel -1.5 (command-relative)
  XTG_LAT=1      lat_vel: |v_y - cmd_vy| while driving forward (crabbing / sideways slide), weight XTG_W_LAT -1
  XTG_TILT=1     tilt_over: (tilt - XTG_TILT_DEG 20 deg) in rad, 0 below; weight XTG_W_TILT -5
                 (stands in for the dropped flat_orientation in the later, faster stages)
"""
import os

import torch
from mjlab.managers.scene_entity_config import SceneEntityCfg

_ROBOT = SceneEntityCfg("robot")
_PAIRS = (("FL", "FR"), ("RL", "RR"))


def pair_similarity(env, command_name: str, std: float = 0.5, asset_cfg=_ROBOT):
    """exp(-err / std^2) * progress; err = sum over both pairs of
    (hip_L + hip_R)^2 + (thigh_L - thigh_R)^2 + (calf_L - calf_R)^2."""
    asset = env.scene[asset_cfg.name]
    ids = getattr(env, "_xtg_pair_ids", None)
    if ids is None:
        ids = [[[asset.find_joints(f"{l}_{j}_joint")[0][0] for l in pair]
                for j in ("hip", "thigh", "calf")] for pair in _PAIRS]
        env._xtg_pair_ids = ids
    q = asset.data.joint_pos
    err = torch.zeros(env.num_envs, device=env.device)
    for hip, thigh, calf in ids:
        err += (q[:, hip[0]] + q[:, hip[1]]).square()            # hips mirrored: L = -R
        err += (q[:, thigh[0]] - q[:, thigh[1]]).square()
        err += (q[:, calf[0]] - q[:, calf[1]]).square()
    cmd = env.command_manager.get_command(command_name)[:, 0]
    v = asset.data.root_link_lin_vel_b[:, 0]
    progress = (v / cmd.clamp(min=0.5)).clamp(0.0, 1.0)
    return torch.exp(-err / std ** 2) * progress


def gallop_gap(env, command_name: str, sensor_name: str = "wheels_ground_contact",
               target: float = 0.04, std: float = 0.02, command_threshold: float = 0.1):
    """At each touchdown, exp(-((t - target) / std)^2), t = time since the same pair's
    other foot touched down."""
    sensor = env.scene[sensor_name]
    d = sensor.data
    first = sensor.compute_first_contact(env.step_dt)                        # [N, 4] FL FR RL RR
    down = d.found > 0
    since_td = torch.where(down, d.current_contact_time, d.last_contact_time + d.current_air_time)
    mate = since_td[:, [1, 0, 3, 2]]
    r = torch.exp(-((mate - target) / std).square()) * first.float()
    cmd = env.command_manager.get_command(command_name)[:, :2].norm(dim=1)
    return r.sum(dim=1) * (cmd > command_threshold)


def abad_mirror(env, asset_cfg=_ROBOT):
    """sum over hip pairs of (theta_L + theta_R)^2."""
    asset = env.scene[asset_cfg.name]
    ids = getattr(env, "_xtg_hip_ids", None)
    if ids is None:
        ids = [[asset.find_joints(f"{l}_hip_joint")[0][0] for l in pair] for pair in _PAIRS]
        env._xtg_hip_ids = ids
    q = asset.data.joint_pos
    return sum((q[:, a] + q[:, b]).square() for a, b in ids)


def yaw_rate_rel_l2(env, command_name: str, asset_cfg=_ROBOT):
    """(w_z - cmd_wz)^2, body frame."""
    asset = env.scene[asset_cfg.name]
    cmd = env.command_manager.get_command(command_name)
    return torch.square(asset.data.root_link_ang_vel_b[:, 2] - cmd[:, 2])


def yaw_hold_rel(env, command_name: str, speed_threshold: float = 0.5, asset_cfg=_ROBOT):
    """|w_z - cmd_wz| while driving forward."""
    asset = env.scene[asset_cfg.name]
    cmd = env.command_manager.get_command(command_name)
    gate = (cmd[:, 0].abs() > speed_threshold).float()
    return (asset.data.root_link_ang_vel_b[:, 2] - cmd[:, 2]).abs() * gate


def lat_vel(env, command_name: str, speed_threshold: float = 0.5, asset_cfg=_ROBOT):
    """|v_y - cmd_vy| in the body frame while driving forward."""
    asset = env.scene[asset_cfg.name]
    cmd = env.command_manager.get_command(command_name)
    gate = (cmd[:, 0].abs() > speed_threshold).float()
    return (asset.data.root_link_lin_vel_b[:, 1] - cmd[:, 1]).abs() * gate


def tilt_over(env, limit_deg: float = 20.0, asset_cfg=_ROBOT):
    """Body tilt from vertical beyond limit_deg, in rad (0 below the limit)."""
    g = env.scene[asset_cfg.name].data.projected_gravity_b
    tilt = torch.acos((-g[:, 2]).clamp(-1.0, 1.0))
    return (tilt - limit_deg * torch.pi / 180.0).clamp(min=0.0)


def apply(cfg, play: bool = False):
    from mjlab.managers import RewardTermCfg
    rw, tw = cfg.rewards, {"command_name": "twist"}
    if os.environ.get("XTG_GALLOP", "0") == "1":
        for name in ("flat_orientation", "ang_vel_xy", "lin_vel_z"):
            rw.pop(name, None)
        rw["pair_similarity"] = RewardTermCfg(func=pair_similarity, params=tw,
            weight=float(os.environ.get("XTG_W_PAIR", "0.5")))
        rw["gallop_gap"] = RewardTermCfg(func=gallop_gap, params=tw,
            weight=float(os.environ.get("XTG_W_GALLOP", "2.0")))
    if os.environ.get("XTG_YAW", "0") == "1":
        rw["abad_mirror"] = RewardTermCfg(func=abad_mirror, weight=float(os.environ.get("XTG_W_ABAD", "-0.5")))
        rw["yaw_rate_rel"] = RewardTermCfg(func=yaw_rate_rel_l2, params=tw,
            weight=float(os.environ.get("XTG_W_YAWRATE", "-0.5")))
        rw["yaw_hold_rel"] = RewardTermCfg(func=yaw_hold_rel, params=tw,
            weight=float(os.environ.get("XTG_W_YAWHOLD", "-1.5")))
    if os.environ.get("XTG_LAT", "0") == "1":
        rw["lat_vel"] = RewardTermCfg(func=lat_vel, params=tw, weight=float(os.environ.get("XTG_W_LAT", "-1.0")))
    if os.environ.get("XTG_TILT", "0") == "1":
        rw["tilt_over"] = RewardTermCfg(func=tilt_over,
            params={"limit_deg": float(os.environ.get("XTG_TILT_DEG", "20"))},
            weight=float(os.environ.get("XTG_W_TILT", "-5.0")))
    return cfg
