"""Wheel pre-spin before touchdown.

At 6.2 m/s it11_b600's stance wheel rim moves at 2.2 m/s (0.59 x no-load),
so each touchdown meets the ground with the rim far slower than the hub and
friction brakes the robot until they match. That happens inside one physics
substep, too fast to see at the policy rate, so this term prices the
mismatch while the wheel is still in the air and about to land, the wheeled
analogue of swing-leg retraction (Seyfarth et al. 2003):

    sum_wheels  (v_hub_fwd - omega * r)^2 * clamp(1 - h / h0, 0, 1) * airborne

with h the wheel's lowest point above the terrain under it (foot_terrain_patch
centre ray minus the radius) and v_hub_fwd the hub's velocity along the base
heading. +omega is forward roll (bottom point velocity v_hub - omega r).
"""

import os

import torch

WHEELS = ("FL", "FR", "RL", "RR")
R_WHEEL = 0.086
# it18: with XT18_RIM_CAP set, only a rim slower than min(v_hub, cap) is
# priced. The hub runs ~6.7 m/s at full stick and the rim tops out at 3.44 m/s,
# so the uncapped error never fell below ~3.3 m/s and taxed every flight phase.
RIM_CAP = os.environ.get("XT18_RIM_CAP")


def wheel_touchdown_spin(env, sensor_name: str = "wheels_ground_contact",
                         patch_name: str = "foot_terrain_patch", h0: float = 0.04,
                         max_err: float = 5.0):
    robot = env.scene["robot"]
    cache = getattr(env, "_xt16_wheel_ids", None)
    if cache is None:
        bodies, _ = robot.find_bodies([f"{w}_wheel" for w in WHEELS], preserve_order=True)
        joints, _ = robot.find_joints([f"{w}_wheel_joint" for w in WHEELS], preserve_order=True)
        cache = env._xt16_wheel_ids = (bodies, joints)
    bodies, joints = cache
    yaw = robot.data.heading_w
    fwd = torch.stack((torch.cos(yaw), torch.sin(yaw)), dim=1)            # [B, 2]
    v_hub = (robot.data.body_link_lin_vel_w[:, bodies, :2] * fwd.unsqueeze(1)).sum(-1)
    rim = robot.data.joint_vel[:, joints] * R_WHEEL
    if RIM_CAP is not None:
        err = (v_hub.clamp(max=float(RIM_CAP)) - rim).clamp(0.0, max_err)
    else:
        err = (v_hub - rim).clamp(-max_err, max_err)
    heights = env.scene[patch_name].data.heights                       # [B, 4, P] axle clearance
    centre = heights.shape[-1] // 2
    h = (heights[:, :, centre] - R_WHEEL).clamp(min=0.0)
    near = (1.0 - h / h0).clamp(0.0, 1.0)
    airborne = ~env.scene[sensor_name].data.found.bool().reshape(near.shape)
    return (err.square() * near * airborne).sum(dim=1)
