import torch

from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr


def speed_gate(env, command_name="twist", v_lo=2.8, v_hi=3.8):
    cmd_x = env.command_manager.get_command(command_name)[:, 0].abs()
    return torch.clamp((cmd_x - v_lo) / (v_hi - v_lo), 0.0, 1.0)


def gated(env, term, floor, v_lo=2.8, v_hi=3.8, **params):
    scale = 1.0 - (1.0 - floor) * speed_gate(env, v_lo=v_lo, v_hi=v_hi)
    return term(env, **params) * scale


def capped_progress(env, command_name, cmd_rate_margin=0.1, **params):
    rate = gpr.directional_progress(env, command_name=command_name, **params)
    cmd_norm = torch.norm(env.command_manager.get_command(command_name)[:, :2], dim=1)
    return torch.minimum(rate, (1.0 + cmd_rate_margin) * cmd_norm)


def stride_air_time(env, sensor_name, command_name="twist", threshold=0.1, max_air=0.3, v_lo=3.0, v_hi=4.0):
    sensor = env.scene[sensor_name]
    first_contact = sensor.compute_first_contact(env.step_dt).float()
    air = sensor.data.last_air_time.clamp(max=max_air)
    reward = torch.sum((air - threshold) * first_contact, dim=1)
    return reward * speed_gate(env, command_name, v_lo, v_hi)
