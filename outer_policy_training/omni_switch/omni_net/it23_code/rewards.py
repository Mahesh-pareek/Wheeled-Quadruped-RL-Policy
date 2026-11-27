"""it23: graded low-speed lateral / yaw tracking term (campaign 01).

The base's lateral and yaw kernels are exp(-(e/std)^2) with std <= 0.25, which
is flat (0.002) when a 0.5 m/s lateral command is ignored, so PPO sees no slope
toward stepping sideways. ``omni_track`` is linear in the response from
"ignore" (0) to "track" (1) on each axis, pays nothing at zero response for any
command (|cmd - 0| / |cmd| = 1), scales down to zero for tiny commands (no
alive bonus for near-zero commands, the it9 v2 failure), and fades out above
vx_lo..vx_hi so yaw at speed keeps its existing reward and integrator.
"""

import torch


def _axis(cmd, meas, floor):
    mag = cmd.abs()
    gate = (mag / floor).clamp(0.0, 1.0)
    return gate * (1.0 - (cmd - meas).abs() / mag.clamp(min=1e-3)).clamp(0.0, 1.0)


def omni_track(env, command_name="twist", lat_floor=0.3, yaw_floor=0.5, vx_lo=1.0, vx_hi=2.0):
    cmd = env.command_manager.get_command(command_name)
    data = env.scene["robot"].data
    low = ((vx_hi - cmd[:, 0].abs()) / (vx_hi - vx_lo)).clamp(0.0, 1.0)
    return low * (_axis(cmd[:, 1], data.root_link_lin_vel_b[:, 1], lat_floor)
                  + _axis(cmd[:, 2], data.root_link_ang_vel_b[:, 2], yaw_floor))
