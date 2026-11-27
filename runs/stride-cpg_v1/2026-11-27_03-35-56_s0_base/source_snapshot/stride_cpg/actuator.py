"""Leg actuator on the organisers' measured o40 torque-speed envelope.

Same PD law and parameters as mjlab's DcMotorActuator; only the torque clip
changes (see measured_envelope.py). The knee is recognised by its 80 N.m
saturation effort (ratio 2 = double torque, half speed). Per-episode strength
randomisation comes from scaling ``force_limit`` (mjlab ``effort_limits`` DR):
strength = force_limit / saturation_effort scales both quadrants.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

import torch

from mjlab.actuator.dc_actuator import DcMotorActuator, DcMotorActuatorCfg
from mjlab.actuator.pd_actuator import pd_torque

from .measured_envelope import BRAKE_LIMIT

HIP_SATURATION = 40.0


def measured_clip(torque, saturation_effort, force_limit, vel):
    ratio = saturation_effort / HIP_SATURATION
    strength = force_limit / saturation_effort
    drive = _drive(vel, ratio)
    lim = torch.where(torque * vel >= 0, drive, BRAKE_LIMIT * ratio) * strength
    return torch.clamp(torque, -lim, lim)


def _drive(vel, ratio):
    # motoring_limit with a per-joint ratio tensor
    from .measured_envelope import C0, C1, C2, PLATEAU
    w = vel.abs() * ratio
    tau = torch.clamp(C0 - C1 * w - C2 * w * w, max=PLATEAU).clamp(min=0.0)
    return tau * ratio


@dataclass(kw_only=True)
class MeasuredLegActuatorCfg(DcMotorActuatorCfg):
    def build(self, entity, target_ids, target_names):
        return MeasuredLegActuator(self, entity, target_ids, target_names)


class MeasuredLegActuator(DcMotorActuator[MeasuredLegActuatorCfg]):
    @staticmethod
    def control_law(params, cmd):
        torque = pd_torque(params["stiffness"], params["damping"], cmd)
        return measured_clip(torque, params["saturation_effort"], params["force_limit"], cmd.vel)

    def _clip_effort(self, effort):
        return measured_clip(effort, self.saturation_effort, self.force_limit, self._joint_vel_clipped)


def to_measured(cfg: DcMotorActuatorCfg) -> MeasuredLegActuatorCfg:
    fields = {f.name: getattr(cfg, f.name) for f in dataclasses.fields(cfg) if f.init}
    return MeasuredLegActuatorCfg(**fields)
