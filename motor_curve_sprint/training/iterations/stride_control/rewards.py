import math
import os

import torch


def progress(env):
    command = env.command_manager.get_command("twist")[:, :2]
    magnitude = torch.linalg.vector_norm(command, dim=1)
    direction = command / magnitude.clamp(min=0.1).unsqueeze(1)
    velocity = env.scene["robot"].data.root_link_lin_vel_b[:, :2]
    delivered = (velocity * direction).sum(dim=1)
    return torch.minimum(delivered, 1.05 * magnitude).clamp(min=-2.0, max=9.5) * (magnitude > 0.1)


def yaw_error(env):
    command = env.command_manager.get_command("twist")[:, 2]
    measured = env.scene["robot"].data.root_link_ang_vel_b[:, 2]
    return (measured - command).square().clamp(max=4.0)


def heading_error(env):
    state = getattr(env, "_stride_heading", None)
    if state is None:
        return torch.zeros(env.num_envs, device=env.device)
    return state["integral"].square()


def launch_progress(env):
    cmd = env.command_manager.get_command("twist")[:, 0]
    launching = (env.episode_length_buf * env.step_dt < 3.0) & (cmd > 4.0)
    vx = env.scene["robot"].data.root_link_lin_vel_b[:, 0]
    return torch.minimum(vx, cmd).clamp(min=-1.0, max=9.5) * launching


def zero_stance(env):
    robot = env.scene["robot"]
    stopped = torch.linalg.vector_norm(env.command_manager.get_command("twist"), dim=1) < 0.1
    error = (robot.data.joint_pos - robot.data.default_joint_pos).reshape(-1, 4, 4)[:, :, :3]
    return error.square().sum(dim=(1, 2)) * stopped


def joint_speed_margin(env):
    from xterra_loco.mjlab.assets.dhav1w.dhav1w_constants import HIP_NO_LOAD_SPEED, KNEE_NO_LOAD_SPEED
    velocity = env.scene["robot"].data.joint_vel.reshape(-1, 4, 4)[:, :, :3]
    limits = torch.tensor([HIP_NO_LOAD_SPEED, HIP_NO_LOAD_SPEED, KNEE_NO_LOAD_SPEED], device=velocity.device)
    # STRIDE_SPEED_MARGIN_FRAC: onset as a fraction of no-load; 0.57 = measured-curve corner (9.9 rad/s hip/thigh) + 10 %
    onset = float(os.environ.get("STRIDE_SPEED_MARGIN_FRAC", "0.9"))
    return (velocity.abs() / limits - onset).clamp(min=0.0, max=3.0).square().sum(dim=(1, 2))


def excessive_tilt(env, limit_deg=60.0):
    return -env.scene["robot"].data.projected_gravity_b[:, 2] < math.cos(math.radians(limit_deg))


def torque_saturation(env):
    """hwfaith: requested leg PD torque beyond the episode's motor curve, summed in units of stall torque."""
    from mjlab.actuator.dc_actuator import dc_motor_clip
    robot = env.scene["robot"]
    data = robot.data
    total = torch.zeros(env.num_envs, device=env.device)
    for act in robot.actuators:
        if not hasattr(act, "velocity_limit_motor") or any("wheel" in n for n in act.target_names):
            continue
        ids = act.target_ids
        dq = data.joint_vel[:, ids]
        tau = act.stiffness * (data.joint_pos_target[:, ids] - data.joint_pos[:, ids]) - act.damping * dq
        excess = (tau - dc_motor_clip(tau, act.saturation_effort, act.velocity_limit_motor, act.force_limit, dq)).abs()
        total += (excess / act.saturation_effort).sum(dim=1)
    return total


def wheel_under_hip(env, deadband=0.05):
    """riskfix: squared fore-aft distance (m, beyond a deadband) of each wheel axle from its thigh (hip-pitch) joint,
    in the base frame. The user's sim-to-real note: the wheel should touch down under the hip."""
    from mjlab.utils.lab_api.math import quat_apply_inverse
    robot = env.scene["robot"]
    ids = getattr(env, "_riskfix_wuh_ids", None)
    if ids is None:
        legs = ["FL", "FR", "RL", "RR"]
        ids = (robot.find_sites([f"{l}_axle" for l in legs], preserve_order=True)[0],
               robot.find_bodies([f"{l}_thigh_link" for l in legs], preserve_order=True)[0])
        env._riskfix_wuh_ids = ids
    rel = robot.data.site_pos_w[:, ids[0]] - robot.data.body_link_pos_w[:, ids[1]]
    quat = robot.data.root_link_quat_w.unsqueeze(1).expand(-1, rel.shape[1], -1)
    dx = quat_apply_inverse(quat.reshape(-1, 4), rel.reshape(-1, 3))[:, 0].reshape(rel.shape[:2])
    return (dx.abs() - deadband).clamp(min=0.0).square().sum(dim=1)
