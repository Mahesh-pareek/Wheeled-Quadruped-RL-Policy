import torch

from iterations.stride_control.policy import heading_update, euler_yaw_rate


def measured_gyro(env, sensor_name="robot/imu_ang_vel", noise=0.2):
    from mjlab.envs import mdp
    stamp = int(env.common_step_counter)
    cached = getattr(env, "_stride_gyro", None)
    if cached is None or cached[0] != stamp:
        gyro = mdp.builtin_sensor(env, sensor_name=sensor_name).clone()
        if env.cfg.observations["actor"].enable_corruption:
            gyro += (2.0 * torch.rand_like(gyro) - 1.0) * noise + _imu_state(env)["bias"]
        cached = (stamp, gyro)
        env._stride_gyro = cached
    return cached[1]


def heading_feat(env, tau_i=4.0, tau_e=0.5, yaw_rate_blend=0.0):
    stamp = int(env.common_step_counter)
    state = getattr(env, "_stride_heading", None)
    if state is None:
        z = torch.zeros(env.num_envs, device=env.device)
        state = {"stamp": -1, "integral": z.clone(), "filtered": z.clone(), "reset_pending": True,
                 "pending_reset": torch.ones(env.num_envs, device=env.device, dtype=torch.bool)}
        env._stride_heading = state
    if state["stamp"] != stamp or state["reset_pending"]:
        fresh = state["pending_reset"]
        update = torch.ones_like(fresh) if state["stamp"] != stamp else fresh.clone()
        integral = state["integral"].masked_fill(fresh, 0.0)
        filtered = state["filtered"].masked_fill(fresh, 0.0)
        command = env.command_manager.get_command("twist")
        speed = torch.linalg.vector_norm(command[:, :2], dim=1)
        gate = ((speed - 0.3) / 0.5).clamp(0.0, 1.0)
        gyro = measured_gyro(env)
        measured = gyro[:, 2]
        if yaw_rate_blend:
            gravity = env.scene["robot"].data.projected_gravity_b
            rate = euler_yaw_rate(gyro, gravity)
            straight = 1.0 - (command[:, 2].abs() / 0.3).clamp(0.0, 1.0)
            measured = measured + yaw_rate_blend * straight * (rate - measured)
        error = gate * (measured - command[:, 2])
        new_integral, new_filtered = heading_update(
            integral, filtered, error, env.step_dt, tau_i, tau_e)
        state["integral"] = torch.where(update, new_integral, state["integral"])
        state["filtered"] = torch.where(update, new_filtered, state["filtered"])
        state["pending_reset"].zero_()
        state["reset_pending"] = False
        state["stamp"] = stamp
    return 2.0 * torch.stack([state["integral"], state["filtered"]], dim=-1)


def _imu_state(env):
    state = getattr(env, "_stride_imu", None)
    if state is None:
        data = env.scene["robot"].data
        z = torch.zeros(env.num_envs, device=env.device)
        state = {"stamp": -1, "g": data.gravity_vec_w.clone(), "v": data.root_link_lin_vel_w.clone(),
                 "tau": z.clone(), "bias": torch.zeros(env.num_envs, 3, device=env.device),
                 "pending": torch.ones(env.num_envs, device=env.device, dtype=torch.bool)}
        env._stride_imu = state
    return state


def imu_gravity(env):
    """29 Nov, ported from the hardware-faithful Stride iteration (it29): tilt as an IMU attitude filter reports it. The accelerometer's
    specific force pulls a world-frame gravity estimate with time constant tau, so it leans under sustained
    acceleration (the realistic back-tester preset uses Mahony kp 0.5, ~2 s: 11.7 deg mean / 22 deg max tilt error on the
    flat 8.5 dash, and the sprint net slows to 4-5 m/s). Envs with tau 0 see the true projected gravity."""
    from mjlab.utils.lab_api.math import quat_apply_inverse
    data = env.scene["robot"].data
    state = _imu_state(env)
    stamp = int(env.common_step_counter)
    pending = state["pending"]
    if state["stamp"] != stamp:
        accel = (data.root_link_lin_vel_w - state["v"]) / env.step_dt
        force = accel - 9.81 * data.gravity_vec_w
        down = -force / torch.linalg.vector_norm(force, dim=1, keepdim=True).clamp_min(1e-6)
        alpha = (env.step_dt / state["tau"].clamp_min(env.step_dt)).unsqueeze(1)
        g = state["g"] + alpha * (down - state["g"])
        state["g"] = g / torch.linalg.vector_norm(g, dim=1, keepdim=True)
        state["stamp"] = stamp
    if pending.any():  # a reset teleports the base: restart from the truth, not from a velocity jump
        state["g"][pending] = data.gravity_vec_w[pending]
        pending.zero_()
    state["v"] = data.root_link_lin_vel_w.clone()
    estimate = quat_apply_inverse(data.root_link_quat_w, state["g"])
    return torch.where((state["tau"] > 0).unsqueeze(1), estimate, data.projected_gravity_b)


def reset_filters(env, env_ids, imu_tau=None, imu_exact=1.0, gyro_bias=0.0):
    if hasattr(env, "_stride_heading"):
        state = env._stride_heading
        state["integral"][env_ids] = 0.0
        state["filtered"][env_ids] = 0.0
        state["pending_reset"][env_ids] = True
        state["reset_pending"] = True
    env._stride_gyro = None
    imu = _imu_state(env)
    imu["pending"][env_ids] = True
    n = len(env_ids) if not isinstance(env_ids, slice) else env.num_envs
    if imu_tau is not None:
        tau = torch.empty(n, device=env.device).uniform_(*imu_tau)
        imu["tau"][env_ids] = torch.where(torch.rand(n, device=env.device) < imu_exact, 0.0, tau)
    if gyro_bias:
        imu["bias"][env_ids] = (2.0 * torch.rand(n, 3, device=env.device) - 1.0) * gyro_bias
