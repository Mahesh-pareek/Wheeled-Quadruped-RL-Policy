"""Hardware-limit terms for it14 (it11_b hardware audit, 5 Nov).

The hardware audit ran
it11_b600 on 59 backtester cases at physics rate and found three problems:

1. Calf past its no-load speed (9.52 rad/s) in 35/59 cases, peak 11.95, and
   the knee meeting its extension stop (-0.86) by up to 0.09 rad. The donor's
   ``limit_joint_vel`` (-0.3, u0 0.85 over all 12 leg joints) and
   ``limit_joint_pos`` (-5, linear, from the 0.9 soft limit) price both, but
   too weakly to stop a swing that lasts a few physics steps.
2. Wheel velocity target at the +-45 deploy clip 6-10% of the time at
   4.5-5.5 m/s, with a raw demand of 53-74 rad/s. Past the clip nothing the
   robot does reads the action, so no term had a gradient there.
3. A 2.5 cm (0 kg) to 5.8 cm (5 kg) crouch at zero command. ``base_height``
   is quadratic (2.5 cm costs 10 * 0.025^2 = 0.006 /s) and ``stand_still``
   needs the measured speed below 0.1 m/s, so neither holds the stance.

Each term is a dead-zone shoulder: exactly zero inside the hardware envelope,
so a legitimate gait inside it pays nothing.
"""

import torch

from mjlab.managers.scene_entity_config import SceneEntityCfg


def speed_shoulder(env, asset_cfg: SceneEntityCfg, w0: float, w1: float,
                   max_excess: float = 4.0):
    """sum(clamp((|w| - w0) / (w1 - w0), 0, max_excess)^2) over the joints.

    0 below w0, 1 at w1 [rad/s]. For the calf w1 is the no-load speed, where
    the motor has no driving torque left; for the wheel it is the 40 rad/s
    usable ceiling (14 * (1 - 40/45) = 1.6 N.m left). Bounded because |w| is
    not bounded by the motor: a back-driven joint is thrown past it.
    """
    w = env.scene[asset_cfg.name].data.joint_vel[:, asset_cfg.joint_ids].abs()
    excess = ((w - w0) / (w1 - w0)).clamp(min=0.0, max=max_excess)
    return excess.square().sum(dim=1)


def upper_stop_barrier(env, asset_cfg: SceneEntityCfg, margin: float = 0.10,
                       max_excess: float = 3.0):
    """sum(clamp((q - (q_max - margin)) / margin, 0, max_excess)^2).

    Measured from the HARD upper limit (the MJCF range), not the 0.9 soft
    limit: 1 at the stop, 4 at 0.1 rad past it. For the calves the upper limit
    is full extension (-0.86), which is the stop the audit sees being hit; the
    flexion stop is never reached.
    """
    asset = env.scene[asset_cfg.name]
    q = asset.data.joint_pos[:, asset_cfg.joint_ids]
    q_max = asset.data.joint_pos_limits[:, asset_cfg.joint_ids, 1]
    excess = ((q - (q_max - margin)) / margin).clamp(min=0.0, max=max_excess)
    return excess.square().sum(dim=1)


def zero_cmd_stance(env, command_name: str = "twist", pose_command_name: str = "base_pose",
                    asset_cfg: SceneEntityCfg = SceneEntityCfg("robot"),
                    command_threshold: float = 0.1, height_gain: float = 10.0,
                    max_height_error: float = 0.15, max_joint_error: float = 0.5):
    """Linear stance error while the twist command is zero.

    sum_j |q_j - q_default_j| (each clamped at max_joint_error) only for envs
    whose base-pose command is the nominal pose, plus height_gain * |h - h_target|
    with h_target = nominal + commanded height deviation for every zero-twist
    env. Linear so the last centimetres keep a gradient. Gated on the command
    only (not on measured stillness like ``stand_still``), so the robot is
    priced while it settles into the crouch, and scaled by uprightness like
    ``base_height_command``. Height is world z (flat ground); on the terrain
    ladder this only shifts a standing robot's target by the local height.
    """
    asset = env.scene[asset_cfg.name]
    twist = env.command_manager.get_command(command_name)
    still = (torch.linalg.vector_norm(twist[:, :2], dim=1) + twist[:, 2].abs()) < command_threshold
    pose = env.command_manager.get_command(pose_command_name)
    nominal_pose = pose.abs().sum(dim=1) < 1e-6
    nominal_h = env.command_manager.get_term(pose_command_name).cfg.default_height
    dq = (asset.data.joint_pos[:, asset_cfg.joint_ids]
          - asset.data.default_joint_pos[:, asset_cfg.joint_ids]).abs()
    joint_err = dq.clamp(max=max_joint_error).sum(dim=1) * nominal_pose
    h_err = (asset.data.root_link_pos_w[:, 2] - (nominal_h + pose[:, 0])).abs()
    h_err = h_err.clamp(max=max_height_error)
    upright = torch.clamp(-asset.data.projected_gravity_b[:, 2], 0.0, 0.7) / 0.7
    return (joint_err + height_gain * h_err) * upright * still
