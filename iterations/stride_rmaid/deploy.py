"""Deployed RMA driver: TorchScript, 360 inputs -> 16 actions, one robot, 50 Hz.

PR #14 driver:  HeadingActor( ReflectedActor( [TurnGainActor]( mlp ) ) )
RMA driver:     RMAHeadingActor( RMAReflectedCore( mlp, phi ) )

RMAReflectedCore keeps the last T policy frames itself (the deployed policy
only receives PR #14's 6-frame observation). Every call it appends the newest
frame, computes z_hat = phi(history) and runs the MLP on [x, z_hat]. For the
mirror average it also mirrors the history, so the mirrored pass uses
phi(mirrored history), the same as during training. On the first call after a
reset the newest frame fills every slot, matching mjlab's history backfill.

The IDH head and the encoder mu are training-only and are not part of the export.
"""
from typing import Optional

import torch
from torch import nn

from iterations.stride_control.policy import HeadingActor

from .mirror import action_maps, frame_maps, history_maps
from .nets import AdaptationModule, newest_frame


class RMAReflectedCore(nn.Module):
    def __init__(self, mlp: nn.Module, adapt: AdaptationModule, weight: float = 0.5,
                 base_gain: float = 0.0, turn_gain: Optional[float] = None):
        super().__init__()
        if not 0.0 <= weight <= 0.5:
            raise ValueError("Reflection weight must lie in [0, 0.5]")
        self.mlp = mlp
        self.adapt = adapt
        self.weight = float(weight)
        self.turn = turn_gain is not None
        self.extra_gain = float((turn_gain if turn_gain is not None else 0.0) - base_gain)
        op, os_ = history_maps(6, heading=True)
        fp, fs = frame_maps()
        ap, as_ = action_maps()
        for name, value in (("obs_perm", op), ("obs_sign", os_), ("frame_perm", fp), ("frame_sign", fs),
                            ("action_perm", ap), ("action_sign", as_)):
            self.register_buffer(name, value)
        self.register_buffer("history", torch.zeros(1, adapt.frames, 60))
        self.register_buffer("started", torch.zeros(1, dtype=torch.bool))

    @torch.jit.export
    def reset(self):
        self.history.zero_()
        self.started.zero_()

    def _turn(self, observation: torch.Tensor) -> torch.Tensor:
        if not self.turn:
            return observation
        adjusted = observation.clone()
        for frame in range(6):
            fraction = (observation[:, 3 * frame + 2].abs() / 0.5).clamp(0.0, 1.0)
            adjusted[:, 18 + 3 * frame + 2] += 0.125 * self.extra_gain * fraction * observation[:, 360 + 2 * frame]
        return adjusted

    def _act(self, observation: torch.Tensor, history: torch.Tensor) -> torch.Tensor:
        z = self.adapt.forward_frames(history)
        return self.mlp(torch.cat([self._turn(observation), z], dim=1))

    def forward(self, observation: torch.Tensor) -> torch.Tensor:
        frame = newest_frame(observation[:, :360]).unsqueeze(1)
        if bool(self.started.item()):
            self.history.copy_(torch.cat([self.history[:, 1:], frame], dim=1))
        else:
            self.history.copy_(frame.expand_as(self.history))
            self.started.fill_(True)
        action = self._act(observation, self.history)
        if self.weight == 0.0:
            return action
        mirrored_obs = observation[:, self.obs_perm] * self.obs_sign
        mirrored_hist = self.history[:, :, self.frame_perm] * self.frame_sign
        reflected = self._act(mirrored_obs, mirrored_hist)[:, self.action_perm] * self.action_sign
        return (1.0 - self.weight) * action + self.weight * reflected


class RMAHeadingActor(HeadingActor):
    @torch.jit.export
    def reset(self):
        self.integral.zero_()
        self.filtered.zero_()
        self.feature_history.zero_()
        self.started.zero_()
        self.core.reset()


def is_rma(actor_state):
    return any(key.startswith("adapt.") for key in actor_state)


def build_rma_driver(weights, activation, export_cfg, state):
    """Build the deployable RMA driver from a checkpoint's weights (PR #14 spec fields)."""
    from iterations.stride_control.policy import build_mlp
    actor = weights["actor_state_dict"]
    mlp = build_mlp(actor, activation)
    z_dim = actor["mlp.0.weight"].shape[1] - 372
    if z_dim <= 0 or actor["adapt.head.weight"].shape[0] != z_dim:
        raise ValueError("RMA driver: MLP width and phi output disagree")
    frames = int(weights.get("rmaid", {}).get("hist", 25))
    adapt = AdaptationModule(frames, z_dim)
    adapt.load_state_dict({k[len("adapt."):]: v for k, v in actor.items() if k.startswith("adapt.")}, strict=True)
    core = RMAReflectedCore(mlp, adapt.eval(), export_cfg["symmetry_weight"],
                            base_gain=export_cfg.get("integral_gain_added", 0.0),
                            turn_gain=export_cfg.get("turn_gain"))
    driver = RMAHeadingActor(core, tau_i=state["tau_i_s"], tau_e=state.get("tau_e_s", 0.5),
                             reset_when_stopped=state.get("reset_when_stopped", False),
                             legacy_reset=state.get("legacy_gyro_backfill_reset", False),
                             yaw_rate_blend=state.get("yaw_rate_blend", 0.0))
    return driver.eval()
