"""Explicit policy-output adaptation; actuator physics remains in deploy.yaml."""
import torch
from torch import nn


class SprintAdapter(nn.Module):
    def __init__(self, expert, thigh_gain=1.0, calf_gain=1.0, thigh_bias=0.0,
                 calf_bias=0.0, wheel_gain=1.0, command_gain=1.0, hip_bias=0.0):
        super().__init__()
        self.expert = expert
        self.command_gain = float(command_gain)
        self.register_buffer("scale", torch.tensor([1.0, thigh_gain, calf_gain, wheel_gain] * 4))
        # Biases are in radians; the deployment action scale is 0.25 rad/action.
        self.register_buffer("bias", torch.tensor([value for side in (1, -1, 1, -1)
            for value in (side * hip_bias / .125, thigh_bias / .25, calf_bias / .25, 0.)]))

    @torch.jit.export
    def reset(self):
        self.expert.reset()

    def forward(self, obs):
        adjusted = obs.clone()
        adjusted[:, :18:3] *= self.command_gain
        return self.expert(adjusted) * self.scale + self.bias


class SprintBlend(nn.Module):
    def __init__(self, baseline, sprint, low=6.0, high=7.0, innovation_limit=0.0,
                 tilt_limit=0.0, rate_limit=0.0, recovery_seconds=3.0, recovery_speed=5.5):
        super().__init__()
        if not 0.0 <= low < high:
            raise ValueError("Invalid sprint gate")
        self.baseline, self.sprint = baseline, sprint
        self.low, self.high = float(low), float(high)
        self.innovation_limit = float(innovation_limit)
        self.tilt_limit = float(tilt_limit)
        self.rate_limit = float(rate_limit)
        if recovery_speed < 0.0 or recovery_speed > low or recovery_seconds < .02:
            raise ValueError("Invalid recovery settings")
        self.recovery_speed = float(recovery_speed)
        self.recovery_ticks = int(recovery_seconds / .02)
        self.register_buffer("guard_ticks", torch.zeros(1))

    @torch.jit.export
    def reset(self):
        self.baseline.reset()
        self.sprint.reset()
        self.guard_ticks.zero_()

    def forward(self, obs):
        gravity = obs[:, 36:54].reshape(-1, 6, 3)
        gyro = obs[:, 18:36].reshape(-1, 6, 3) / .25
        predicted = gravity[:, :-1] + .02 * torch.cross(gravity[:, :-1], gyro[:, :-1], dim=2)
        innovation = (predicted - gravity[:, 1:]).square().sum(dim=2).sqrt().amax(dim=1)
        tilt = gravity[:, -1, :2].square().sum(dim=1).sqrt()
        rate = gyro[:, -1, :2].square().sum(dim=1).sqrt()
        unsafe = torch.zeros_like(innovation, dtype=torch.bool)
        if self.innovation_limit > 0.0:
            unsafe = unsafe | (innovation > self.innovation_limit)
        if self.tilt_limit > 0.0:
            unsafe = unsafe | (tilt > self.tilt_limit)
        if self.rate_limit > 0.0:
            unsafe = unsafe | (rate > self.rate_limit)
        self.guard_ticks.copy_(torch.where(unsafe, float(self.recovery_ticks), (self.guard_ticks - 1.0).clamp(min=0.0)))
        guarded = self.guard_ticks > 0.0
        baseline_obs = obs.clone()
        ceiling = torch.where(guarded, self.recovery_speed, 7.0).reshape(-1, 1)
        baseline_obs[:, :18:3] = torch.minimum(baseline_obs[:, :18:3], ceiling)
        a, b = self.baseline(baseline_obs), self.sprint(obs)
        f = ((obs[:, 15:16] - self.low) / (self.high - self.low)).clamp(0, 1)
        # Explicit pose requests continue to use the validated baseline.
        pose = obs[:, 357:360].abs().amax(dim=1, keepdim=True)
        f = f * (1.0 - (pose / 0.03).clamp(0, 1))
        f = f * (~guarded).float().reshape(-1, 1)
        w = f.square() * (3.0 - 2.0 * f)
        return (1.0 - w) * a + w * b
