import os
import math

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
    if os.environ.get("STRIDE_BENCH_MOTOR") == "1":     # measured curve: zero torque at 24.3 / 12.15 rad/s
        limits = torch.tensor([24.3, 24.3, 12.15], device=velocity.device)
    else:
        limits = torch.tensor([HIP_NO_LOAD_SPEED, HIP_NO_LOAD_SPEED, KNEE_NO_LOAD_SPEED], device=velocity.device)
    return (velocity.abs() / limits - 0.9).clamp(min=0.0, max=3.0).square().sum(dim=(1, 2))


def excessive_tilt(env, limit_deg=60.0):
    return -env.scene["robot"].data.projected_gravity_b[:, 2] < math.cos(math.radians(limit_deg))
