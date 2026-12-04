"""Limit downward wheel-target slew during a nose-down transient at startup."""

import argparse
from pathlib import Path
from typing import Tuple

import torch
from torch import nn


class StartupWheelLimit(nn.Module):
    def __init__(self, inner, slew_rad_s2: float, rate_gate: float):
        super().__init__()
        self.inner = inner
        self.step_rad_s = slew_rad_s2 * 0.02
        self.rate_gate = rate_gate
        self.register_buffer("wheel_actions", torch.tensor([3, 7, 11, 15]))
        self.register_buffer("wheel_velocity", torch.tensor([233, 237, 241, 245]))
        self.register_buffer("previous_target", torch.zeros(1, 4))
        self.used = False
        self.remaining = 0
        self.relative_pitch = 0.0
        self.previous_command = 0.0
        self.duration = 100  # 2 s at the deployment period of 20 ms.

    def forward(self, observation: torch.Tensor) -> torch.Tensor:
        action = self.inner(observation)
        command = float(observation[0, 15])
        command_drops = command < self.previous_command - 0.001
        self.previous_command = command
        eligible = (
            2.75 <= command <= 3.20
            and abs(float(observation[0, 16])) <= 0.15
            and abs(float(observation[0, 17])) <= 0.15
            and float(observation[0, 357:360].abs().max()) <= 0.001
        )
        if not self.used and eligible:
            actual = observation.index_select(1, self.wheel_velocity) / 0.05
            if float(actual.abs().max()) <= 3.0:
                self.remaining = self.duration
                self.used = True
                self.relative_pitch = 0.0
        if self.remaining == 0:
            if not self.used:
                self.previous_target.copy_(action.index_select(1, self.wheel_actions))
            return action

        elapsed = self.duration - self.remaining
        self.remaining -= 1
        # The short gyro integral is relative to the start. It avoids the
        # accelerometer's apparent tilt during forward acceleration.
        pitch_rate = float(observation[0, 34]) / 0.25
        self.relative_pitch += pitch_rate * 0.02
        if not eligible or command_drops or self.relative_pitch <= 0.0 or pitch_rate <= self.rate_gate:
            self.previous_target.copy_(action.index_select(1, self.wheel_actions))
            return action

        release = max(0.0, float(elapsed - 90) / 9.0)
        increment = self.step_rad_s + (80.0 - self.step_rad_s) * release
        floor = (self.previous_target - increment / 10.0).clamp_min(0.0)
        wheel_target = action.index_select(1, self.wheel_actions)
        limited = torch.where(wheel_target >= 0.0, torch.maximum(wheel_target, floor), wheel_target)
        self.previous_target.copy_(limited)
        return action.clone().index_copy_(1, self.wheel_actions, limited)


class ResettableStartupWheelLimit(StartupWheelLimit):
    @torch.jit.export
    def reset(self) -> None:
        self.inner.reset()
        self.used = False
        self.remaining = 0
        self.relative_pitch = 0.0
        self.previous_command = 0.0
        self.previous_target.zero_()

    @torch.jit.export
    def window(self, joint_velocity: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        return self.inner.window(joint_velocity)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--slew", type=float, default=100.0)
    parser.add_argument("--rate-gate", type=float, default=0.0)
    args = parser.parse_args()
    if not 0.0 < args.slew <= 1000.0:
        raise ValueError("Wheel target slew must be in (0, 1000] rad/s²")
    if not 0.0 <= args.rate_gate <= 2.0:
        raise ValueError("Pitch-rate gate must be in [0, 2] rad/s")

    torch.set_num_threads(1)
    inner = torch.jit.load(str(args.parent), map_location="cpu").eval()
    wrapper = ResettableStartupWheelLimit if hasattr(inner, "reset") else StartupWheelLimit
    scripted = torch.jit.script(wrapper(inner, args.slew, args.rate_gate).eval())
    scripted.save(str(args.output))


if __name__ == "__main__":
    main()
