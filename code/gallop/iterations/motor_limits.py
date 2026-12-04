"""Motor-limit penalties (18 Nov): the hardware derates joints at their limits and clips torque to the
DC curve, which the sim does not charge for. No-op unless XTM=1.

  motor_excess  sum over 16 joints of (|tau_req| beyond XTM_FRAC (0.95) x DC torque-speed curve / stall)^2,
                tau_req = kp (q* - q) + kd (dq* - dq) before the clip            weight XTM_W_TRQ   (-1.0)
  joint_stop    sum over 12 leg joints of ((m - distance to hard stop) / m)^2, m = XTM_MARGIN 0.10 rad
                                                                                   weight XTM_W_STOP  (-5.0)
  joint_speed   sum over 12 leg joints of clamp((|w| - 0.9 w_nl) / (0.1 w_nl), 0, 4)^2
                                                                                   weight XTM_W_SPEED (-0.5)
  XTM_CALF=1 (it16_c on, 18 Nov: the calves sat on the torque-speed bound 25-39% of a stride):
  calf_speed    sum over 4 calves of clamp((|w| - 0.95 w_nl) / (0.05 w_nl), 0, 4)^2   weight XTM_W_CALFV (-3.0)
  motor_sat     number of the 16 joints whose requested torque is past the DC curve this step
                                                                                   weight XTM_W_SAT   (-0.5)
"""
import os

import torch
from mjlab.actuator.dc_actuator import dc_motor_clip
from mjlab.managers.scene_entity_config import SceneEntityCfg

from xterra_loco.mjlab.assets.dhav1w import dhav1w_constants as K

_ROBOT = SceneEntityCfg("robot")
# (kp, kd, stall, continuous, no-load) per joint type, from dhav1w_constants
_TYPES = {
    "hip": (K.STIFFNESS_HIP, K.DAMPING_HIP, K.EFFORT_HIP, K.EFFORT_HIP, K.HIP_NO_LOAD_SPEED),
    "thigh": (K.STIFFNESS_HIP, K.DAMPING_HIP, K.EFFORT_HIP, K.EFFORT_HIP, K.HIP_NO_LOAD_SPEED),
    "calf": (K.STIFFNESS_KNEE, K.DAMPING_KNEE, K.EFFORT_KNEE, K.EFFORT_KNEE, K.KNEE_NO_LOAD_SPEED),
    "wheel": (0.0, K.WHEEL_DAMPING, K.WHEEL_SATURATION_EFFORT, K.EFFORT_WHEEL, K.WHEEL_NO_LOAD_SPEED),
}


def _params(env):
    p = getattr(env, "_xtm", None)
    if p is None:
        asset = env.scene[_ROBOT.name]
        ids, rows = [], []
        for name in asset.joint_names:
            kind = name.split("_")[1]
            ids.append(asset.find_joints(name)[0][0])
            rows.append(_TYPES[kind])
        t = torch.tensor(rows, device=env.device, dtype=torch.float32)
        legs = [i for i, n in zip(ids, asset.joint_names) if "wheel" not in n]
        p = dict(ids=torch.tensor(ids, device=env.device), kp=t[:, 0], kd=t[:, 1], sat=t[:, 2],
                 cont=t[:, 3], vnl=t[:, 4], legs=torch.tensor(legs, device=env.device),
                 legs_vnl=t[[ids.index(i) for i in legs], 4])
        env._xtm = p
    return p


def motor_excess(env, frac: float = 0.95):
    """Requested torque beyond frac x the DC curve, in units of stall torque, squared, summed."""
    d, p = env.scene[_ROBOT.name].data, _params(env)
    i = p["ids"]
    req = p["kp"] * (d.joint_pos_target[:, i] - d.joint_pos[:, i]) + p["kd"] * (d.joint_vel_target[:, i] - d.joint_vel[:, i])
    ok = dc_motor_clip(req, frac * p["sat"], p["vnl"], frac * p["cont"], d.joint_vel[:, i])
    return ((req - ok).abs() / p["sat"]).square().sum(dim=1)


def joint_stop(env, margin: float = 0.10):
    """Barrier inside each leg joint's hard stop: 0 at margin, 1 at the stop, quadratic."""
    d, p = env.scene[_ROBOT.name].data, _params(env)
    j = p["legs"]
    q, lim = d.joint_pos[:, j], d.joint_pos_limits[:, j]
    dist = torch.minimum(q - lim[..., 0], lim[..., 1] - q)
    return ((margin - dist) / margin).clamp(min=0.0, max=4.0).square().sum(dim=1)


def joint_speed(env, start: float = 0.9):
    """Leg joint speed shoulder: 0 at start x no-load, 1 at no-load, capped at 4."""
    d, p = env.scene[_ROBOT.name].data, _params(env)
    w0 = start * p["legs_vnl"]
    x = ((d.joint_vel[:, p["legs"]].abs() - w0) / (p["legs_vnl"] - w0)).clamp(min=0.0, max=4.0)
    return x.square().sum(dim=1)


def calf_speed(env, start: float = 0.95):
    """Firm calf speed limit: 0 below start x no-load, 1 at no-load, capped at 16."""
    d, p = env.scene[_ROBOT.name].data, _params(env)
    c = p.get("calf")
    if c is None:
        asset = env.scene[_ROBOT.name]
        c = p["calf"] = torch.tensor([asset.find_joints(f"{l}_calf_joint")[0][0] for l in ("FL", "FR", "RL", "RR")],
                                     device=env.device)
    vnl = float(K.KNEE_NO_LOAD_SPEED)
    x = ((d.joint_vel[:, c].abs() - start * vnl) / ((1.0 - start) * vnl)).clamp(min=0.0, max=4.0)
    return x.square().sum(dim=1)


def motor_sat(env, tol: float = 0.01):
    """Count of joints whose PD request is past the DC torque-speed curve (by more than tol x stall)."""
    d, p = env.scene[_ROBOT.name].data, _params(env)
    i = p["ids"]
    req = p["kp"] * (d.joint_pos_target[:, i] - d.joint_pos[:, i]) + p["kd"] * (d.joint_vel_target[:, i] - d.joint_vel[:, i])
    ok = dc_motor_clip(req, p["sat"], p["vnl"], p["cont"], d.joint_vel[:, i])
    return ((req - ok).abs() > tol * p["sat"]).float().sum(dim=1)


def apply(cfg, play: bool = False):
    if os.environ.get("XTM", "0") != "1":
        return cfg
    from mjlab.managers import RewardTermCfg
    f = lambda k, v: float(os.environ.get(k, v))  # noqa: E731
    cfg.rewards["motor_excess"] = RewardTermCfg(func=motor_excess, weight=f("XTM_W_TRQ", "-1.0"),
                                                params={"frac": f("XTM_FRAC", "0.95")})
    cfg.rewards["joint_stop"] = RewardTermCfg(func=joint_stop, weight=f("XTM_W_STOP", "-5.0"),
                                              params={"margin": f("XTM_MARGIN", "0.10")})
    cfg.rewards["joint_speed"] = RewardTermCfg(func=joint_speed, weight=f("XTM_W_SPEED", "-0.5"))
    if os.environ.get("XTM_CALF", "0") == "1":
        cfg.rewards["calf_speed"] = RewardTermCfg(func=calf_speed, weight=f("XTM_W_CALFV", "-3.0"))
        cfg.rewards["motor_sat"] = RewardTermCfg(func=motor_sat, weight=f("XTM_W_SAT", "-0.5"))
    return cfg
