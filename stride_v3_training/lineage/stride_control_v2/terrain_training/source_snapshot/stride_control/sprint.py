"""Explicit policy-output adaptation; actuator physics remains in deploy.yaml."""
import torch
from torch import nn


class SprintAdapter(nn.Module):
    def __init__(self, expert, thigh_gain=1.0, calf_gain=1.0, thigh_bias=0.0,
                 calf_bias=0.0, wheel_gain=1.0, command_gain=1.0):
        super().__init__()
        self.expert = expert
        self.command_gain = float(command_gain)
        self.register_buffer("scale", torch.tensor([1.0, thigh_gain, calf_gain, wheel_gain] * 4))
        # Biases are in radians; the deployment action scale is 0.25 rad/action.
        self.register_buffer("bias", torch.tensor([0.0, thigh_bias / 0.25, calf_bias / 0.25, 0.0] * 4))

    @torch.jit.export
    def reset(self):
        self.expert.reset()

    def forward(self, obs):
        adjusted = obs.clone()
        adjusted[:, :18:3] *= self.command_gain
        return self.expert(adjusted) * self.scale + self.bias


class SprintBlend(nn.Module):
    def __init__(self, baseline, sprint, low=6.0, high=7.0):
        super().__init__()
        if not 0.0 <= low < high:
            raise ValueError("Invalid sprint gate")
        self.baseline, self.sprint = baseline, sprint
        self.low, self.high = float(low), float(high)

    @torch.jit.export
    def reset(self):
        self.baseline.reset()
        self.sprint.reset()

    def forward(self, obs):
        a, b = self.baseline(obs), self.sprint(obs)
        f = ((obs[:, 15:16] - self.low) / (self.high - self.low)).clamp(0, 1)
        # Explicit pose requests continue to use the validated baseline.
        pose = obs[:, 357:360].abs().amax(dim=1, keepdim=True)
        f = f * (1.0 - (pose / 0.03).clamp(0, 1))
        w = f.square() * (3.0 - 2.0 * f)
        return (1.0 - w) * a + w * b
