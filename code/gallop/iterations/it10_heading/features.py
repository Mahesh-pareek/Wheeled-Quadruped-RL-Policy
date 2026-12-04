"""Heading-error integrator: the yaw feedback a 6-frame MLP cannot compute.

it9_e drifts +0.03 rad/s open loop (44 deg and 40 m over an unsteered 100 m at
5 m/s; 116 deg with a 5 kg front-left payload). The bias is invisible to the
actor: within-stride yaw wobble is ~0.8 rad/s RMS, the gyro noise is +-0.2,
and the 6-frame history spans 0.12 s, less than one stride (0.16-0.32 s).

Two filtered signals of the measured yaw-rate error e = wz_meas - wz_cmd:

* ``I``: leaky integral, time constant ``tau_i``. A steady bias b settles at
  b * tau_i (0.03 rad/s -> 0.12 rad at 4 s), i.e. an estimate of the heading
  error the pilot would see. Clipped to +-``clip_i``.
* ``E``: first-order low-pass, time constant ``tau_e``; the stride-averaged
  yaw-rate error.

Both are computed from the SAME noisy gyro sample the actor sees. In training
the obs term draws its own sample with the actor's noise model (U(-0.2, 0.2)
rad/s); in deployment ``HeadingWrapper`` reads the deployed observation, so
the feature carries exactly the noise that observation has. ``step`` is the
one update rule both paths use.
"""

import os

import torch

DT = 0.02          # policy step [s]
TAU_I = 4.0
TAU_E = 0.5
CLIP_I = 1.5       # rad
SCALE_I = 2.0      # network-input scale
SCALE_E = 2.0
ANG_NOISE = 0.2    # rad/s, the actor's base_ang_vel noise (env_cfgs.py)
YAW_RATE_BLEND = float(os.environ.get("XT10_YAW_RATE", "0"))   # 0 = body-z rate (stock), 1 = Euler yaw rate


def speed_gate(v_cmd: torch.Tensor, v0: float, v1: float) -> torch.Tensor:
    """0 below |v_cmd| = v0, 1 above v1, linear between; all ones when v0 <= 0.

    Turning in place with the integrator on self-collided twice in the
    scorecard (track_0_0_+-1): it demands the full commanded turn from a
    gait that cannot turn in place safely. Gating by commanded linear speed
    keeps heading hold for the dash and turns at speed only.
    """
    if v0 <= 0.0:
        return torch.ones_like(v_cmd)
    return ((v_cmd - v0) / max(v1 - v0, 1e-6)).clamp(0.0, 1.0)


def step(i: torch.Tensor, e_lp: torch.Tensor, err: torch.Tensor, dt: float = DT,
         tau_i: float = TAU_I, tau_e: float = TAU_E, clip_i: float = CLIP_I):
    i = (i * (1.0 - dt / tau_i) + err * dt).clamp(-clip_i, clip_i)
    e_lp = e_lp + (dt / tau_e) * (err - e_lp)
    return i, e_lp


def heading_feat(env, command_name="twist", sensor_name="robot/imu_ang_vel",
                 tau_i=TAU_I, tau_e=TAU_E, noise=ANG_NOISE, gate_v0=0.0, gate_v1=0.8):
    """Obs term, (num_envs, 2): [SCALE_I * I, SCALE_E * E]. Updates once per env step."""
    from mjlab.envs import mdp

    st = getattr(env, "_xt10_feat", None)
    n = env.num_envs
    if st is None:
        z = torch.zeros(n, device=env.device)
        st = {"i": z.clone(), "e": z.clone(), "step": -1}
        env._xt10_feat = st
    stamp = int(env.common_step_counter)
    if st["step"] != stamp:
        from iterations.imu_robust import corrupt_gyro  # identity unless XTI_GBIAS / XTI_GGAIN
        gyro = corrupt_gyro(env, mdp.builtin_sensor(env, sensor_name=sensor_name))
        wz = gyro[:, 2]
        if YAW_RATE_BLEND > 0.0:
            # Euler yaw rate (sin(roll) w_y + cos(roll) w_z) / cos(pitch), from the projected gravity. The gallop rocks in
            # pitch and roll together, which turns the robot while the body-z rate averages ~0 (4 m/s: -19 deg in 15 s
            # that the body-z integral never sees, while heading_hold_long charges the true heading). Same formula as
            # Stride's euler_yaw_rate and the deploy wrapper policy/euler_gallop.py.
            g = env.scene["robot"].data.projected_gravity_b
            rate = -(gyro[:, 1] * g[:, 1] + gyro[:, 2] * g[:, 2]) / (g[:, 1].square() + g[:, 2].square()).clamp(min=0.25)
            wz = wz + YAW_RATE_BLEND * (rate - wz)
        if noise:
            wz = wz + (torch.rand_like(wz) * 2.0 - 1.0) * noise
        c3 = env.command_manager.get_command(command_name)
        cmd = c3[:, 2]
        gate = speed_gate(torch.linalg.vector_norm(c3[:, :2], dim=1), gate_v0, gate_v1)
        fresh = env.episode_length_buf <= 0
        i = torch.where(fresh, torch.zeros_like(st["i"]), st["i"])
        e = torch.where(fresh, torch.zeros_like(st["e"]), st["e"])
        st["i"], st["e"] = step(i, e, gate * (wz - cmd), env.step_dt, tau_i, tau_e)
        st["step"] = stamp
    return torch.stack([SCALE_I * st["i"], SCALE_E * st["e"]], dim=-1)


class HeadingWrapper(torch.nn.Module):
    """Deploy-contract TorchScript actor: 360-d term-major input -> 16 actions.

    Keeps the integrator state and the feature's own 6-frame history as
    buffers, the same pattern rsl_rl uses to export recurrent policies. State
    resets on the first call and whenever the input history is backfilled
    (all 6 frames identical, which the deploy runner does at episode start).
    """

    def __init__(self, mlp, hist=6, frame=60, ang_off=18, cmd_off=0, ang_scale=0.25,
                 tau_i=TAU_I, tau_e=TAU_E, gate_v0=0.0, gate_v1=0.8):
        super().__init__()
        self.gate_v0, self.gate_v1 = float(gate_v0), float(gate_v1)
        self.cmd_x = cmd_off + 3 * (hist - 1)
        self.mlp = mlp
        self.hist, self.frame = hist, frame
        # Term-major, oldest first: newest frame of a 3-wide term starting at
        # ``off`` is off + 3 * (hist - 1). z is component 2.
        self.ang_z = ang_off + 3 * (hist - 1) + 2
        self.cmd_z = cmd_off + 3 * (hist - 1) + 2
        self.ang_scale = ang_scale
        self.tau_i, self.tau_e = float(tau_i), float(tau_e)
        self.dt, self.si, self.se = float(DT), float(SCALE_I), float(SCALE_E)
        self.register_buffer("i", torch.zeros(1))
        self.register_buffer("e", torch.zeros(1))
        self.register_buffer("fh", torch.zeros(1, 2 * hist))
        self.register_buffer("started", torch.zeros(1))

    @torch.jit.export
    def reset(self):
        self.i.zero_(); self.e.zero_(); self.fh.zero_(); self.started.zero_()

    def forward(self, x):
        # Backfilled history: every frame of base_ang_vel equals the newest.
        blk = x[0, 18:18 + 3 * self.hist].reshape(self.hist, 3)
        backfill = bool((blk - blk[-1:]).abs().max() == 0.0)
        if backfill or self.started.item() == 0.0:
            self.reset()
        wz = x[0, self.ang_z] / self.ang_scale
        cmd = x[0, self.cmd_z]
        v = torch.linalg.vector_norm(x[0, self.cmd_x:self.cmd_x + 2]).reshape(1)
        gate = speed_gate(v, self.gate_v0, self.gate_v1)
        i, e = step(self.i, self.e, gate * (wz - cmd).reshape(1), self.dt, self.tau_i, self.tau_e)
        self.i.copy_(i); self.e.copy_(e)
        f = torch.stack([self.si * i[0], self.se * e[0]]).reshape(1, 2)
        if self.started.item() == 0.0:
            self.fh.copy_(f.repeat(1, self.hist))
        else:
            self.fh.copy_(torch.cat([self.fh[:, 2:], f], dim=1))
        self.started.fill_(1.0)
        return self.mlp(torch.cat([x, self.fh.expand(x.shape[0], -1)], dim=1))
