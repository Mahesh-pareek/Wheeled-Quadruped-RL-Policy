"""IMU corruption for training (XTI_* knobs). Off unless a knob is set; never applied to play/eval.

    XTI_LAG_MAX   max IMU latency in policy steps (20 ms each) on the actor's base_ang_vel and
                  projected_gravity; lag drawn from [0, XTI_LAG_MAX] by mjlab's DelayBuffer.   e.g. 1
    XTI_LAG_HOLD  probability the lag is kept from the previous step (so it changes in runs)    default 0.9
    XTI_GBIAS     per-episode gyro bias, uniform +-XTI_GBIAS rad/s per axis                    e.g. 0.05
    XTI_GGAIN     per-episode gyro gain error, uniform 1 +- XTI_GGAIN                           e.g. 0.05
    XTI_PBIAS     per-episode projected-gravity offset, uniform +-XTI_PBIAS per axis, renormalised
                  (0.02 ~ 1.1 deg of IMU mount tilt)                                            e.g. 0.02
    XTI_MAHONY_KP the actor's projected gravity comes from a Mahony filter (gain kp, no integral term) on the
                  measured (biased) gyro and an accelerometer, as the realistic back-tester's
                  --attitude-estimator mahony (scripts/_hw_realism.py MahonyAttitude). Accelerometer = specific
                  force from the change in base velocity over the policy step; the filter starts at the true
                  attitude at reset and is stepped in XTI_MAHONY_SUB sub-steps per policy step.   e.g. 0.5
    XTI_MAHONY_SHARE share of envs that see the filter's gravity (the rest see the true one)    default 1.0
    XTI_MAHONY_SUB   sub-steps per policy step                                                default 4

The gyro bias and gain also reach the heading features (it10 heading_feat): on the robot, the
policy wrapper integrates the measured (biased) yaw rate, so in training the integrator must see
the same corrupted gyro. Only the actor's IMU terms are delayed; the critic keeps clean values.

Why: the arena's imu_gbias_cruise50 (0.03 rad/s gyro bias) and imu_n4_cruise50 (gyro noise 0.08)
scenarios fail 7-8/8 for the gallop chain at 5 m/s with a lateral shove.
"""

import os

import torch

E = os.environ.get
LAG_MAX = int(E("XTI_LAG_MAX", "0"))
LAG_HOLD = float(E("XTI_LAG_HOLD", "0.9"))
GBIAS = float(E("XTI_GBIAS", "0"))
GGAIN = float(E("XTI_GGAIN", "0"))
PBIAS = float(E("XTI_PBIAS", "0"))
MKP = float(E("XTI_MAHONY_KP", "0"))
MSHARE = float(E("XTI_MAHONY_SHARE", "1.0"))
MSUB = int(E("XTI_MAHONY_SUB", "4"))


def active() -> bool:
    return any((LAG_MAX, GBIAS, GGAIN, PBIAS, MKP))


def _state(env):
    st = getattr(env, "_xti", None)
    if st is None:
        n, d = env.num_envs, env.device
        st = {"gbias": torch.zeros(n, 3, device=d), "ggain": torch.ones(n, 1, device=d),
              "pbias": torch.zeros(n, 3, device=d)}
        env._xti = st
    return st


def imu_resample(env, env_ids, gbias, ggain, pbias):
    """Reset event: draw this episode's gyro bias / gain and gravity offset."""
    st = _state(env)
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    k = len(env_ids)
    u = lambda *s: torch.rand(*s, device=env.device) * 2.0 - 1.0  # noqa: E731
    st["gbias"][env_ids] = u(k, 3) * gbias
    st["ggain"][env_ids] = 1.0 + u(k, 1) * ggain
    st["pbias"][env_ids] = u(k, 3) * pbias


def corrupt_gyro(env, w):
    """(n, 3) measured angular velocity -> biased, gain-scaled. Identity when off."""
    if not (GBIAS or GGAIN):
        return w
    st = _state(env)
    return w * st["ggain"] + st["gbias"]


def imu_ang_vel(env, sensor_name="robot/imu_ang_vel"):
    from mjlab.envs import mdp
    return corrupt_gyro(env, mdp.builtin_sensor(env, sensor_name=sensor_name))


def imu_projected_gravity(env, **params):
    from mjlab.envs import mdp
    g = mdp.projected_gravity(env, **params)
    if not PBIAS:
        return g
    g = g + _state(env)["pbias"]
    return g / torch.linalg.vector_norm(g, dim=-1, keepdim=True).clamp_min(1e-6)


# --- Mahony attitude filter (XTI_MAHONY_KP) -------------------------------------------------------------------------
def _qmul(a, b):
    aw, ax, ay, az = a.unbind(-1); bw, bx, by, bz = b.unbind(-1)
    return torch.stack([aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
                        aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw], -1)


def _rotate_inv(q, v):
    """v (world) -> body frame of q (w, x, y, z), q unit."""
    w, u = q[..., :1], -q[..., 1:]
    t = 2.0 * torch.cross(u, v, dim=-1)
    return v + w * t + torch.cross(u, t, dim=-1)


def _mahony_state(env):
    st = _state(env)
    if "mq" not in st:
        a = env.scene["robot"].data
        st["mq"] = a.root_link_quat_w.clone()
        st["mv"] = a.root_link_lin_vel_w.clone()
        st["mstamp"] = torch.full((1,), -1, dtype=torch.long, device=env.device)
        st["mon"] = torch.rand(env.num_envs, device=env.device) < MSHARE
    return st


def mahony_reset(env, env_ids):
    """Reset event: the filter restarts at the true attitude (calibrated on the stand, as the back-tester)."""
    st = _mahony_state(env)
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    a = env.scene["robot"].data
    st["mq"][env_ids] = a.root_link_quat_w[env_ids]
    st["mv"][env_ids] = a.root_link_lin_vel_w[env_ids]
    st["mon"][env_ids] = torch.rand(len(env_ids), device=env.device) < MSHARE


def _mahony_step(env, st):
    a = env.scene["robot"].data
    dt = float(env.step_dt)
    qt = a.root_link_quat_w
    v = a.root_link_lin_vel_w
    acc_w = (v - st["mv"]) / dt
    acc_w[:, 2] += 9.81                                  # specific force: up when at rest
    st["mv"] = v.clone()
    acc_b = _rotate_inv(qt, acc_w)
    w_b = corrupt_gyro(env, _rotate_inv(qt, a.root_link_ang_vel_w))
    up_meas = acc_b / torch.linalg.vector_norm(acc_b, dim=-1, keepdim=True).clamp_min(1e-6)
    q = st["mq"]; h = dt / MSUB
    zup = torch.zeros_like(up_meas); zup[:, 2] = 1.0
    for _ in range(MSUB):
        up_est = _rotate_inv(q, zup)
        rate = w_b + MKP * torch.cross(up_meas, up_est, dim=-1)
        ang = torch.linalg.vector_norm(rate, dim=-1, keepdim=True) * h
        axis = rate / torch.linalg.vector_norm(rate, dim=-1, keepdim=True).clamp_min(1e-9)
        dq = torch.cat([torch.cos(ang / 2), axis * torch.sin(ang / 2)], -1)
        q = _qmul(q, dq)
        q = q / torch.linalg.vector_norm(q, dim=-1, keepdim=True)
    st["mq"] = q


def mahony_projected_gravity(env, **params):
    """Actor projected gravity from the Mahony filter (true gravity for envs outside XTI_MAHONY_SHARE)."""
    from mjlab.envs import mdp
    g_true = mdp.projected_gravity(env, **params)
    st = _mahony_state(env)
    c = int(env.common_step_counter)
    if int(st["mstamp"].item()) != c:                    # one filter step per env step
        _mahony_step(env, st); st["mstamp"].fill_(c)
    zdn = torch.zeros_like(g_true); zdn[:, 2] = -1.0
    g = _rotate_inv(st["mq"], zdn)
    if PBIAS:
        g = g + st["pbias"]
        g = g / torch.linalg.vector_norm(g, dim=-1, keepdim=True).clamp_min(1e-6)
    return torch.where(st["mon"][:, None], g, g_true)


def apply(cfg, play: bool = False):
    if play or not active():
        return cfg
    from mjlab.envs import mdp
    from mjlab.managers import EventTermCfg

    terms = cfg.observations["actor"].terms
    g, p = terms["base_ang_vel"], terms["projected_gravity"]
    assert g.func is mdp.builtin_sensor, g.func
    assert p.func is mdp.projected_gravity, p.func
    if GBIAS or GGAIN:
        g.func = imu_ang_vel
    if PBIAS:
        p.func = imu_projected_gravity
    if MKP:
        p.func = mahony_projected_gravity
        cfg.events["mahony_reset"] = EventTermCfg(func=mahony_reset, mode="reset", params={})
    if LAG_MAX:
        for t in (g, p):
            t.delay_min_lag, t.delay_max_lag, t.delay_hold_prob = 0, LAG_MAX, LAG_HOLD
    if GBIAS or GGAIN or PBIAS:
        cfg.events["imu_resample"] = EventTermCfg(
            func=imu_resample, mode="reset", params={"gbias": GBIAS, "ggain": GGAIN, "pbias": PBIAS})
    print(f"[imu_robust] lag 0..{LAG_MAX} (hold {LAG_HOLD}) gbias {GBIAS} ggain {GGAIN} pbias {PBIAS} "
          f"mahony kp {MKP} share {MSHARE} sub {MSUB}",
          flush=True)
    return cfg
