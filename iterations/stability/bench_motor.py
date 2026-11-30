"""Copied unchanged from outer_policy_training/gallop_sprint/code.patch (iterations/stride_control/bench_motor.py),
plus one addition for the Tao et al. arm (STAB_BENCH_TMIN, below), so the gallop and slow-net trainers can use the
same measured curve the sprint net trained with.

STAB_BENCH_TMIN=<s>    each world's torque envelope is scaled by a fixed draw from U(s, 1) (the P50 curve is a median:
                       half the bench samples sit below it), so the policy keeps margin on a weak or hot unit.

Measured leg-actuator torque-speed curve for training (26 Nov, user: "use the new motor curve ... use the mirror of that
curve for braking / lower cap", "add penalty for exceeding the torque limits by 90%").

Bench data (21 Nov, o40 actuator, gear 10, joint-side torque sensor, 27.5 V), motoring side:
    hip / thigh   f(w) = min(38.71, 53.34 - 0.9759 w - 0.04997 w^2),  zero at 24.3 rad/s
    knee          torque x2, speed /2  ->  2 f(2 w): plateau 77.4 N.m, zero at 12.15 rad/s
Braking uses the mirror of the same curve, so the envelope is |tau| <= s f(k |w|) in all four quadrants
(s = k = 1 for hip/thigh, 2 for the knee). Wheels keep the simulator's DC law (the bench data has no wheel).

STRIDE_BENCH_MOTOR=1   hip/thigh/knee actuators use this envelope instead of the simulator's linear DC law
STRIDE_BENCH_MOTOR=mix:<p>  (28 Nov, user: "train on both motors") a fixed share p of the simulated robots (worlds) uses the
                       measured envelope, the rest the simulator's DC law; the same worlds for every leg actuator
                       (bench_mask), so a robot is entirely one motor model. p = 1 is identical to STRIDE_BENCH_MOTOR=1.
STRIDE_W_TRQ90=<w>     reward weight (negative) of torque_over_90: sum over the 12 leg joints of
                       clamp((|tau| - 0.9 lim) / (0.1 lim), 0, 1)  -> 0 below 90 % of the curve, 1 per joint at the curve
"""
from __future__ import annotations

from dataclasses import dataclass

import torch

from mjlab.actuator.dc_actuator import DcMotorActuator, DcMotorActuatorCfg, dc_motor_clip
from mjlab.actuator.pd_actuator import IdealPdActuator, pd_torque

A0, A1, A2, PLATEAU = 53.34, 0.9759, 0.04997, 38.71
ZERO_SPEED = 24.3          # hip / thigh; knee 12.15


def bench_frac() -> float:
    """Share of worlds on the measured curve from STRIDE_BENCH_MOTOR: '1' -> 1.0, 'mix:<p>' -> p, else 0."""
    import os
    v = os.environ.get("STRIDE_BENCH_MOTOR", "")
    if v == "1":
        return 1.0
    if v.startswith("mix:"):
        p = float(v[4:])
        if not 0.0 <= p <= 1.0:
            raise ValueError(f"STRIDE_BENCH_MOTOR={v}: share must be in [0, 1]")
        return p
    return 0.0


def bench_mask(nworld: int, frac: float, device) -> torch.Tensor:
    """Deterministic per-world bool mask, True = measured curve; worlds spread evenly (golden-ratio sequence)."""
    u = (torch.arange(nworld, dtype=torch.float64, device=device) * 0.6180339887498949) % 1.0
    return (u < frac)


def bench_limit(vel: torch.Tensor, t_scale, v_scale) -> torch.Tensor:
    w = vel.abs() * v_scale
    return (A0 - A1 * w - A2 * w * w).clamp(min=0.0, max=PLATEAU) * t_scale


class BenchMotorActuator(DcMotorActuator):
    param_names = (*IdealPdActuator.param_names, "saturation_effort", "velocity_limit_motor", "bench_t", "bench_v",
                   "bench_on")

    @staticmethod
    def control_law(params, cmd):
        tau = pd_torque(params["stiffness"], params["damping"], cmd)
        lim = bench_limit(cmd.vel, params["bench_t"], params["bench_v"])
        tau_bench = torch.clamp(tau, min=-lim, max=lim)
        tau_dc = dc_motor_clip(tau, params["saturation_effort"], params["velocity_limit_motor"], params["force_limit"],
                               cmd.vel)
        return torch.where(params["bench_on"] > 0.5, tau_bench, tau_dc)

    def initialize(self, mj_model, model, data, device):
        super().initialize(mj_model, model, data, device)
        shape = (data.nworld, len(self._target_names))
        self.bench_t = torch.full(shape, float(self.cfg.bench_t), dtype=torch.float, device=device)
        import os
        tmin = float(os.environ.get("STAB_BENCH_TMIN", "1.0"))
        if tmin < 1.0:   # one draw per world, the same for every leg joint of that robot (fixed seed: same worlds every run)
            g = torch.Generator(device="cpu").manual_seed(4207)
            u = torch.rand(data.nworld, generator=g).to(device)
            self.bench_t = self.bench_t * (tmin + (1.0 - tmin) * u).unsqueeze(1)
        self.bench_v = torch.full(shape, float(self.cfg.bench_v), dtype=torch.float, device=device)
        on = bench_mask(data.nworld, float(self.cfg.bench_frac), device)
        self.bench_on = on.to(torch.float).unsqueeze(1).expand(shape).contiguous()


@dataclass(kw_only=True)
class BenchMotorActuatorCfg(DcMotorActuatorCfg):
    bench_t: float = 1.0
    bench_v: float = 1.0
    bench_frac: float = 1.0

    def build(self, entity, target_ids, target_names):
        return BenchMotorActuator(self, entity, target_ids, target_names)


def to_bench(actuator_cfg, frac: float = 1.0):
    """Leg DcMotorActuatorCfg -> BenchMotorActuatorCfg (same fields); knee gets torque x2 / speed /2; share frac of worlds."""
    import dataclasses
    exprs = " ".join(actuator_cfg.target_names_expr)
    if "wheel" in exprs:
        return actuator_cfg
    knee = "calf" in exprs
    fields = {f.name: getattr(actuator_cfg, f.name) for f in dataclasses.fields(actuator_cfg)
              if f.name not in ("bench_t", "bench_v", "bench_frac")}   # an actuator Stride already put on its curve
    return BenchMotorActuatorCfg(**fields, bench_t=2.0 if knee else 1.0, bench_v=2.0 if knee else 1.0, bench_frac=frac)


def torque_over_90(env):
    st = getattr(env, "_bench_legs", None)
    robot = env.scene["robot"]
    if st is None:
        ids, names = robot.find_joints((".*_hip_joint", ".*_thigh_joint", ".*_calf_joint"), preserve_order=True)
        scale = torch.tensor([2.0 if "calf" in n else 1.0 for n in names], device=env.device)
        st = env._bench_legs = (torch.as_tensor(ids, device=env.device), scale)
    ids, scale = st
    tau = robot.data.qfrc_actuator[:, ids].abs()
    lim = bench_limit(robot.data.joint_vel[:, ids], scale, scale)
    return ((tau - 0.9 * lim) / (0.1 * lim).clamp(min=1e-3)).clamp(min=0.0, max=1.0).sum(-1)
