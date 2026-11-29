"""Pair similarity: front legs match each other, rear legs match each other (bound-like)."""

import torch
from mjlab.managers.scene_entity_config import SceneEntityCfg

_ROBOT = SceneEntityCfg("robot")
_PAIRS = (("FL", "FR"), ("RL", "RR"))


def pair_similarity(env, command_name: str, std: float = 0.5, asset_cfg=_ROBOT):
    """exp(-err / std^2) * progress; err = sum over both pairs of
    (hip_L + hip_R)^2 + (thigh_L - thigh_R)^2 + (calf_L - calf_R)^2."""
    asset = env.scene[asset_cfg.name]
    ids = getattr(env, "_xt_pair_ids", None)
    if ids is None:                                              # look joints up once
        ids = [[[asset.find_joints(f"{l}_{j}_joint")[0][0] for l in pair]
                for j in ("hip", "thigh", "calf")] for pair in _PAIRS]
        env._xt_pair_ids = ids
    q = asset.data.joint_pos
    err = torch.zeros(env.num_envs, device=env.device)
    for hip, thigh, calf in ids:
        err += (q[:, hip[0]] + q[:, hip[1]]).square()            # hips are mirrored: L = -R
        err += (q[:, thigh[0]] - q[:, thigh[1]]).square()
        err += (q[:, calf[0]] - q[:, calf[1]]).square()
    cmd = env.command_manager.get_command(command_name)[:, 0]
    v = asset.data.root_link_lin_vel_b[:, 0]
    progress = (v / cmd.clamp(min=0.5)).clamp(0.0, 1.0)          # standing still earns nothing
    return torch.exp(-err / std ** 2) * progress


def pair_antiphase(env, command_name: str, sensor_name: str = "wheels_ground_contact",
                   asset_cfg=_ROBOT):
    """1 when only the front pair or only the rear pair is on the ground, else 0; times progress.
    Trot (one front + one rear down), pronk (all down) and flight all score 0."""
    c = env.scene[sensor_name].data.found > 0                    # [N, 4]: FL FR RL RR
    front, rear = c[:, 0] | c[:, 1], c[:, 2] | c[:, 3]
    cmd = env.command_manager.get_command(command_name)[:, 0]
    v = env.scene[asset_cfg.name].data.root_link_lin_vel_b[:, 0]
    progress = (v / cmd.clamp(min=0.5)).clamp(0.0, 1.0)          # standing still earns nothing
    return (front ^ rear).float() * progress


def roll_level(env, rate_w: float = 0.01, asset_cfg=_ROBOT):
    """Roll only: g_y^2 (sideways lean) + rate_w * wx^2 (roll rate). Pitch is left free."""
    d = env.scene[asset_cfg.name].data
    return d.projected_gravity_b[:, 1].square() + rate_w * d.root_link_ang_vel_b[:, 0].square()


def gallop_gap(env, command_name: str, sensor_name: str = "wheels_ground_contact",
               target: float = 0.04, std: float = 0.02, command_threshold: float = 0.1):
    """At each touchdown, exp(-((t - target) / std)^2), t = time since the same pair's
    other foot touched down. 40 ms = ~14% of v1's 280 ms stride (gallop: 10-20%)."""
    d = env.scene[sensor_name].data
    first = env.scene[sensor_name].compute_first_contact(env.step_dt)        # [N, 4]
    down = d.found > 0
    since_td = torch.where(down, d.current_contact_time,                     # mate still down
                           d.last_contact_time + d.current_air_time)         # mate already up
    mate = since_td[:, [1, 0, 3, 2]]                                         # FL<->FR, RL<->RR
    r = torch.exp(-((mate - target) / std).square()) * first.float()
    cmd = env.command_manager.get_command(command_name)[:, :2].norm(dim=1)
    return r.sum(dim=1) * (cmd > command_threshold)
