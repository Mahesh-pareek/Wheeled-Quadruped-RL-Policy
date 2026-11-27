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
            gravity = imu_gravity(env)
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
    """Tilt as an IMU attitude filter reports it (backtester complementary_gravity with an exact gyro, run in the
    world frame): the accelerometer's specific force pulls the estimate with time constant tau, so it leans
    under sustained acceleration. Envs with tau 0 see the true projected gravity."""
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


def delayed(env, key, inner, **params):
    """Sub-step sensor delay (it29_n): (1 - f) * now + f * the previous policy step, f drawn per episode in
    reset_filters, so f 0.25 at 20 ms steps ~ 5 ms. mjlab's own observation delay only shifts whole policy steps."""
    now = inner(env, **params)
    stamp = int(env.common_step_counter)
    state = env.__dict__.setdefault("_stride_delay", {})
    s = state.get(key)
    if s is None:
        s = state[key] = {"stamp": -1, "prev": now.clone(), "out": now,
                          "pending": torch.zeros(env.num_envs, device=env.device, dtype=torch.bool)}
    if s["stamp"] != stamp:
        prev = torch.where(s["pending"].unsqueeze(1), now, s["prev"])  # a reset starts from the fresh reading
        imu = _imu_state(env)
        f = imu.setdefault("delay", torch.zeros(env.num_envs, device=env.device)).unsqueeze(1)
        s["out"] = now + f * (prev - now)
        s["prev"] = now.clone()
        s["stamp"] = stamp
    elif s["pending"].any():  # reset after this step's read: only the reset rows restart
        rows = s["pending"].unsqueeze(1)
        s["out"] = torch.where(rows, now, s["out"])
        s["prev"] = torch.where(rows, now, s["prev"])
    s["pending"].zero_()
    return s["out"]


def reset_filters(env, env_ids, imu_tau=None, imu_exact=1.0, gyro_bias=0.0, obs_delay=0.0):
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
    if obs_delay:
        imu.setdefault("delay", torch.zeros(env.num_envs, device=env.device))
        imu["delay"][env_ids] = torch.rand(n, device=env.device) * obs_delay
        for state in getattr(env, "_stride_delay", {}).values():
            state["pending"][env_ids] = True


REALISM_WIDTH = 15


def motor_law(env):
    """hwfaith privileged critic input: the episode's leg-motor blend u (0 = evaluator's law, 1 = measured curve)."""
    u = getattr(env, "hw_law_u", None)
    return u if u is not None else torch.zeros(env.num_envs, 1, device=env.device)


def realism_params(env):
    """it30 privileged critic input: what the episode's randomisation hides from the actor (IMU filter tau, gyro bias,
    sensor delay, payload mass and CoM, wheel grip), plus the actor's tilt-estimate error. Roughly unit-scaled."""
    from mjlab.envs.mdp.dr._core import _select_default_values
    robot = env.scene["robot"]
    cache = getattr(env, "_it30_ids", None)
    if cache is None:
        base = robot.indexing.body_ids[robot.find_bodies(("base",))[0]].long()
        wheels = robot.indexing.geom_ids[robot.find_geoms(tuple(f"{l}_wheel_collision" for l in ("FL", "FR", "RL", "RR")))[0]].long()
        cache = env._it30_ids = (base, wheels)
    base, wheels = cache
    model, imu = env.sim.model, _imu_state(env)
    all_envs = torch.arange(env.num_envs, device=env.device)
    mass0 = _select_default_values(env, "body_mass", all_envs, base)[:, 0]
    ipos0 = _select_default_values(env, "body_ipos", all_envs, base)[:, 0]
    mass = model.body_mass[:, base[0]]
    payload = (mass - mass0).clamp(min=0.0)
    com = torch.where((payload > 1e-3).unsqueeze(1), (model.body_ipos[:, base[0]] * mass.unsqueeze(1)
                      - ipos0 * mass0.unsqueeze(1)) / payload.clamp(min=1e-3).unsqueeze(1), 0.0)
    friction = model.geom_friction[:, wheels].mean(1)
    timeconst = model.geom_solref[:, wheels, 0].mean(1)
    delay = imu.get("delay", torch.zeros(env.num_envs, device=env.device))
    tilt_error = imu_gravity(env) - env.scene["robot"].data.projected_gravity_b
    return torch.cat([(imu["tau"] / 2.0).unsqueeze(1), imu["bias"] * 50.0, (delay * 2.0).unsqueeze(1),
                      (payload / 5.0).unsqueeze(1), com * torch.tensor([10.0, 10.0, 5.0], device=env.device),
                      friction[:, :1], friction[:, 2:] * 100.0, (timeconst * 20.0).unsqueeze(1),
                      tilt_error * 5.0], dim=1).clamp(-5.0, 5.0)
