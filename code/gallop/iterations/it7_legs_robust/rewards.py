"""it7 reward terms: go straight when commanded straight, land softly, choose the cheap gait.

Measured on the donor (legs_v5lim) in the backtester, 4 November:

* It circles: 7-18 rad of heading change per straight dash (0.1-0.2 rad/s).
  The hind pair runs 0.42 of a cycle apart instead of 0.50 (front pair: 0.50),
  so left and right hind pushes are unequal every stride.
* Duty factor 0.15 and peak wheel force 3.5 body weights; RL calf on its
  torque-speed bound 62% of the run.

Biomechanics behind the terms:

* Froude number Fr = v^2 / (g h) sets where quadrupeds change gait: walk to
  trot near Fr 0.5, trot to gallop near Fr 2-3 (Alexander and Jayes 1983;
  Heglund and Taylor 1988). With hip height h = 0.40 m, Fr 2.0-3.5 is
  2.8-3.7 m/s, the same band where the wheels run out (3.44 m/s). Below it
  rolling is the cheap gait, above it legs are needed. ``froude_speed``
  converts, and env_cfg puts every speed gate on that band.
* Animals pick the gait that minimises cost of transport at each speed
  (Hoyt and Taylor 1981). The it5 positive-power CoT term stays on, and the
  wheels are unlocked again, so rolling can win at low speed.
* Peak limb force scales roughly as 1 / duty factor at a given speed
  (Alexander 1984): short stance means hard landings. ``peak_wheel_force``
  charges force above ``limit_bw`` body weights per wheel, which pushes stance
  longer instead of capping speed.
* Bilateral symmetry (Hildebrand's symmetrical gaits) comes from the mirror
  loss in rl.py; ``yaw_rate_error`` and ``heading_hold`` remove any net
  turning that symmetry alone cannot (an equivariant policy can still settle
  into a lead-leg limit cycle).
"""

import math

import torch

HIP_HEIGHT = 0.40  # m, stance hip height over ground (default pose, flat)
G = 9.81


def froude_speed(froude, hip_height=HIP_HEIGHT):
    return math.sqrt(froude * G * hip_height)


def _yaw(quat_w):
    w, x, y, z = quat_w.unbind(-1)
    return torch.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))


def _body_weight(robot):
    masses = robot.data.model.body_mass
    ids = robot.data.indexing.body_ids
    mass = masses[ids].sum().unsqueeze(0) if masses.ndim == 1 else masses[:, ids].sum(dim=1)
    return mass.clamp(min=1.0) * G


STRIDE_TAU = 0.3  # s, about one stride of the donor's 3.3 Hz gait


def stride_avg(env, key, value, tau=STRIDE_TAU):
    """Per-env exponential moving average over ~one stride, restarted on reset.

    Trunk yaw and sway oscillate within every stride of a legged gait, in
    animals as in the donor; tracking terms should judge the stride-averaged
    motion the pilot actually sees, not the oscillation (gate B, 4 Nov:
    instantaneous yaw and lateral kernels cost the leg gait 1.35 per step
    against rolling).
    """
    state = getattr(env, key, None)
    if state is None or state.shape != value.shape:
        state = value.clone()
    alpha = min(1.0, env.step_dt / tau)
    state = torch.where(env.episode_length_buf <= 1, value, state + alpha * (value - state))
    setattr(env, key, state)
    return state


def track_yaw_stride_exp(env, command_name="twist", k=0.4, std_min=0.1, std_max=0.5):
    """``track_ang_vel_z_percmd_exp`` on the stride-averaged yaw rate."""
    cmd_yaw = env.command_manager.get_command(command_name)[:, 2]
    wz = stride_avg(env, "_xt_avg_wz", env.scene["robot"].data.root_link_ang_vel_b[:, 2])
    std = torch.clamp(k * cmd_yaw.abs(), std_min, std_max)
    return torch.exp(-torch.square(cmd_yaw - wz) / (std * std))


def track_lat_stride_exp(env, command_name="twist", k=0.4, std_min=0.25, std_max=1.0):
    """``track_lin_vel_y_percmd_exp`` on the stride-averaged lateral velocity."""
    cmd_y = env.command_manager.get_command(command_name)[:, 1]
    vy = stride_avg(env, "_xt_avg_vy", env.scene["robot"].data.root_link_lin_vel_b[:, 1])
    std = torch.clamp(k * cmd_y.abs(), std_min, std_max)
    return torch.exp(-torch.square(cmd_y - vy) / (std * std))


def yaw_rate_error(env, command_name="twist", min_cmd=0.2):
    """|stride-averaged yaw rate - commanded| while moving.

    The exponential kernel (std 0.1 at a zero yaw command) is flat once the
    error passes ~0.3 rad/s, so a policy turning at 0.5 rad/s feels no pull
    back; a linear term keeps the gradient.
    """
    cmd = env.command_manager.get_command(command_name)
    wz = stride_avg(env, "_xt_avg_wz_err", env.scene["robot"].data.root_link_ang_vel_b[:, 2])
    moving = torch.linalg.vector_norm(cmd[:, :2], dim=1) > min_cmd
    return torch.where(moving, (wz - cmd[:, 2]).abs(), torch.zeros_like(wz))


def heading_hold(env, command_name="twist", max_err=0.5, min_cmd=0.2):
    """|heading - integrated commanded yaw| since the last command change.

    A pilot only fixes drift it can see; this charges the accumulated heading
    error a constant 0.1 rad/s bias builds up, which an instantaneous yaw-rate
    term underweights. The reference resets on episode reset and whenever the
    command changes.
    """
    robot = env.scene["robot"]
    cmd = env.command_manager.get_command(command_name)
    yaw = _yaw(robot.data.root_link_quat_w)
    ref = getattr(env, "_xt_heading_ref", None)
    last = getattr(env, "_xt_heading_cmd", None)
    if ref is None or ref.shape != yaw.shape:
        ref, last = yaw.clone(), cmd.clone()
    fresh = (env.episode_length_buf <= 1) | (cmd - last).abs().amax(dim=1).gt(1e-4)
    ref = torch.where(fresh, yaw, ref + cmd[:, 2] * env.step_dt)
    env._xt_heading_ref, env._xt_heading_cmd = ref, cmd.clone()
    err = torch.remainder(yaw - ref + math.pi, 2.0 * math.pi) - math.pi
    moving = torch.linalg.vector_norm(cmd[:, :2], dim=1) > min_cmd
    return torch.where(moving, err.abs().clamp(max=max_err), torch.zeros_like(err))


def peak_wheel_force(env, sensor_name, limit_bw=2.0):
    """Sum over wheels of (|F| / body weight - limit)^2 above the limit."""
    force = env.scene[sensor_name].data.force  # [B, 4, 3], net per wheel
    bw = _body_weight(env.scene["robot"])
    ratio = torch.linalg.vector_norm(force, dim=-1) / bw.unsqueeze(-1)
    return (ratio - limit_bw).clamp(min=0.0).square().sum(dim=1)
