"""Measured leg-actuator torque-speed curve for training (26 Nov, user: "use the new motor curve ... use the mirror of that
curve for braking / lower cap", "add penalty for exceeding the torque limits by 90%").

Bench data (21 Nov, o40 actuator, gear 10, joint-side torque sensor, 27.5 V), motoring side:
    hip / thigh   f(w) = min(38.71, 53.34 - 0.9759 w - 0.04997 w^2),  zero at 24.3 rad/s
    knee          torque x2, speed /2  ->  2 f(2 w): plateau 77.4 N.m, zero at 12.15 rad/s
Braking uses the mirror of the same curve, so the envelope is |tau| <= s f(k |w|) in all four quadrants
(s = k = 1 for hip/thigh, 2 for the knee). Wheels keep the simulator's DC law (the bench data has no wheel).

STRIDE_BENCH_MOTOR=1   hip/thigh/knee actuators use this envelope instead of the simulator's linear DC law
STRIDE_W_TRQ90=<w>     reward weight (negative) of torque_over_90: sum over the 12 leg joints of
                       clamp((|tau| - 0.9 lim) / (0.1 lim), 0, 1)  -> 0 below 90 % of the curve, 1 per joint at the curve
"""
from __future__ import annotations

from dataclasses import dataclass

import torch

from mjlab.actuator.dc_actuator import DcMotorActuator, DcMotorActuatorCfg
from mjlab.actuator.pd_actuator import IdealPdActuator, pd_torque

A0, A1, A2, PLATEAU = 53.34, 0.9759, 0.04997, 38.71
ZERO_SPEED = 24.3          # hip / thigh; knee 12.15


def bench_limit(vel: torch.Tensor, t_scale, v_scale) -> torch.Tensor:
    w = vel.abs() * v_scale
    return (A0 - A1 * w - A2 * w * w).clamp(min=0.0, max=PLATEAU) * t_scale


class BenchMotorActuator(DcMotorActuator):
    param_names = (*IdealPdActuator.param_names, "saturation_effort", "velocity_limit_motor", "bench_t", "bench_v")

    @staticmethod
    def control_law(params, cmd):
        tau = pd_torque(params["stiffness"], params["damping"], cmd)
        lim = bench_limit(cmd.vel, params["bench_t"], params["bench_v"])
        return torch.clamp(tau, min=-lim, max=lim)

    def initialize(self, mj_model, model, data, device):
        super().initialize(mj_model, model, data, device)
        shape = (data.nworld, len(self._target_names))
        self.bench_t = torch.full(shape, float(self.cfg.bench_t), dtype=torch.float, device=device)
        self.bench_v = torch.full(shape, float(self.cfg.bench_v), dtype=torch.float, device=device)


@dataclass(kw_only=True)
class BenchMotorActuatorCfg(DcMotorActuatorCfg):
    bench_t: float = 1.0
    bench_v: float = 1.0

    def build(self, entity, target_ids, target_names):
        return BenchMotorActuator(self, entity, target_ids, target_names)


def to_bench(actuator_cfg):
    """Leg DcMotorActuatorCfg -> BenchMotorActuatorCfg (same fields); knee gets torque x2 / speed /2."""
    import dataclasses
    exprs = " ".join(actuator_cfg.target_names_expr)
    if "wheel" in exprs:
        return actuator_cfg
    knee = "calf" in exprs
    fields = {f.name: getattr(actuator_cfg, f.name) for f in dataclasses.fields(actuator_cfg)}
    return BenchMotorActuatorCfg(**fields, bench_t=2.0 if knee else 1.0, bench_v=2.0 if knee else 1.0)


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
