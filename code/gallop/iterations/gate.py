"""Review-meet gate terms (24 Nov): calm, smooth wheel-legged motion with a safe self-gap and sideways tracking.

The organisers' deployability gate rejects heavy leg use when it is not needed (their example: following 4 m/s),
jerky joints, self-collision risk (a distance margin may be added), and not tracking VY. Each knob is off unless set:

  GATE_W_ACC      weight of leg_joint_acc = sum over the 12 leg joints of joint_acc^2 [rad^2/s^4]   e.g. -2e-6
  GATE_W_AIR      weight of wheels_airborne = number of wheels off the ground, while |cmd vx| < GATE_AIR_VMAX
                  (legs may stride above it)                                                       e.g. -0.5
  GATE_AIR_VMAX   default 3.5 m/s (rolling alone reaches ~3.5 m/s: 45 rad/s no-load x 0.086 m wheel radius)
  GATE_W_GAP      weight of self_gap = sum over the backtester's self-clearance pairs of
                  clamp((GATE_GAP_D0 - gap) / 0.01, 0, 3)  (self_clearance.py geometry)            e.g. -1.0
  GATE_GAP_D0     gap the penalty starts at, default 0.04 m
  GATE_W_VY       weight given to the existing track_lin_vel_y (and track_lin_vel_y_lin) terms       e.g. 1.5
  GATE_W_HIP      weight given to the existing joint_deviation_hip term (hip side joint near 0)       e.g. -0.5
  GATE_W_HIPACC   weight of hip_joint_acc = sum over the 4 hip side joints of joint_acc^2 (erratic hips)  e.g. -1e-5
  GATE_W_HIPVEL   weight of hip_joint_vel = sum over the 4 hip side joints of joint_vel^2            e.g. -0.05
  GATE_W_HEADING  weight given to the existing heading_error term (Stride: squared leaky integral of yaw error;
                  pair with STRIDE_HEADING_TAU=20 so slow drift is not forgotten)                     e.g. -4.0
  GATE_W_FEETAIR  weight given to the existing feet_air_time reward (the gallop chain pays +0.5 for air time)  e.g. 0

  GATE_W_HEADDRIFT weight of heading_drift = h^2, h = leaky integral of (yaw rate - commanded yaw rate) [rad],
                  time constant GATE_HEADING_TAU (default 20 s), integrated only while |cmd yaw rate| <
                  GATE_HEADING_STRAIGHT (0.1) and zeroed otherwise, capped at GATE_HEADING_CLAMP (0.5 rad), zeroed at
                  each episode start (27 Nov fix: uncapped, it reached -5..-7 per step under the heading controller
                  and the policy learned to fall to end it) (legs-only rebuild,
                  26 Nov: the lineage's own yaw terms price the yaw RATE, not the accumulated heading)   e.g. -3.0

Used by the gallop chain (iterations/hard_conditions.apply), the Stride stack (stride_control/env_cfg.py) and the
legs-only rebuild.
"""
import os

import torch

E = os.environ.get
W_ACC = float(E("GATE_W_ACC", "0"))
W_AIR = float(E("GATE_W_AIR", "0"))
AIR_VMAX = float(E("GATE_AIR_VMAX", "3.5"))
W_GAP = float(E("GATE_W_GAP", "0"))
GAP_D0 = float(E("GATE_GAP_D0", "0.04"))
W_VY = E("GATE_W_VY")
W_HIP = E("GATE_W_HIP")
W_FEETAIR = E("GATE_W_FEETAIR")
W_HIPACC = float(E("GATE_W_HIPACC", "0"))
W_HIPVEL = float(E("GATE_W_HIPVEL", "0"))
W_HEADING = E("GATE_W_HEADING")
W_HEADDRIFT = float(E("GATE_W_HEADDRIFT", "0"))
HEADING_TAU = float(E("GATE_HEADING_TAU", "20"))
HEADING_STRAIGHT = float(E("GATE_HEADING_STRAIGHT", "0.1"))   # |cmd yaw rate| below this counts as "go straight"
HEADING_CLAMP = float(E("GATE_HEADING_CLAMP", "0.5"))         # |h| cap [rad]: worst case = weight x 0.25 per step


def leg_joint_acc(env):
    st = getattr(env, "_gate_legs", None)
    robot = env.scene["robot"]
    if st is None:
        ids, _ = robot.find_joints((".*_hip_joint", ".*_thigh_joint", ".*_calf_joint"))
        st = env._gate_legs = torch.as_tensor(ids, device=env.device)
    return torch.sum(torch.square(robot.data.joint_acc[:, st]), dim=1)


def _hips(env):
    st = getattr(env, "_gate_hips", None)
    if st is None:
        ids, _ = env.scene["robot"].find_joints((".*_hip_joint",))
        st = env._gate_hips = torch.as_tensor(ids, device=env.device)
    return st


def hip_joint_acc(env):
    return torch.sum(torch.square(env.scene["robot"].data.joint_acc[:, _hips(env)]), dim=1)


def hip_joint_vel(env):
    return torch.sum(torch.square(env.scene["robot"].data.joint_vel[:, _hips(env)]), dim=1)


def wheels_airborne(env, vmax: float = AIR_VMAX, sensor_name: str = "wheels_ground_contact"):
    air = (env.scene[sensor_name].data.current_air_time > 0.0).float().sum(-1)
    cmd = env.command_manager.get_command("twist")
    return air * (cmd[:, 0].abs() < vmax).float()


def self_gap(env, d0: float = GAP_D0):
    from iterations.self_clearance import _gaps
    g = _gaps(env, "_gate_gap")
    return ((d0 - g) / 0.01).clamp(min=0.0, max=3.0).sum(-1)


def heading_drift(env, command_name: str = "twist", tau: float = HEADING_TAU):
    robot = env.scene["robot"]
    h = getattr(env, "_gate_heading", None)
    if h is None:
        h = env._gate_heading = torch.zeros(env.num_envs, device=env.device)
    cmd = env.command_manager.get_command(command_name)
    straight = cmd[:, 2].abs() < HEADING_STRAIGHT              # only drift while NOT asked to turn
    h[(env.episode_length_buf <= 1) | ~straight] = 0.0         # fresh episode, or a turn command: start over
    err = robot.data.root_link_ang_vel_b[:, 2] - cmd[:, 2]
    dt = env.step_dt
    h.mul_(1.0 - dt / tau).add_(torch.nan_to_num(err, nan=0.0) * dt * straight.float()).clamp_(-HEADING_CLAMP, HEADING_CLAMP)
    return h.square()


def active() -> bool:
    return any((W_ACC, W_AIR, W_GAP, W_VY is not None, W_HIP is not None, W_FEETAIR is not None, W_HIPACC, W_HIPVEL, W_HEADING is not None, W_HEADDRIFT))


def apply(cfg, play: bool = False):
    if play or not active():
        return cfg
    from mjlab.managers import RewardTermCfg
    rw = cfg.rewards
    if W_ACC:
        rw["gate_leg_joint_acc"] = RewardTermCfg(func=leg_joint_acc, weight=W_ACC, params={})
    if W_AIR:
        rw["gate_wheels_airborne"] = RewardTermCfg(func=wheels_airborne, weight=W_AIR, params={})
    if W_GAP:
        rw["gate_self_gap"] = RewardTermCfg(func=self_gap, weight=W_GAP, params={})
    if W_VY is not None:
        for name in ("track_lin_vel_y", "track_lin_vel_y_lin"):
            if name in rw:
                rw[name].weight = float(W_VY)
    if W_HIP is not None and "joint_deviation_hip" in rw:
        rw["joint_deviation_hip"].weight = float(W_HIP)
    if W_HIPACC:
        rw["gate_hip_joint_acc"] = RewardTermCfg(func=hip_joint_acc, weight=W_HIPACC, params={})
    if W_HIPVEL:
        rw["gate_hip_joint_vel"] = RewardTermCfg(func=hip_joint_vel, weight=W_HIPVEL, params={})
    if W_HEADING is not None and "heading_error" in rw:
        rw["heading_error"].weight = float(W_HEADING)
    if W_HEADDRIFT:
        rw["gate_heading_drift"] = RewardTermCfg(func=heading_drift, weight=W_HEADDRIFT, params={})
    if W_FEETAIR is not None and "feet_air_time" in rw:
        rw["feet_air_time"].weight = float(W_FEETAIR)
    return cfg
