"""Explicit policy-output adaptation; actuator physics remains in deploy.yaml."""
import torch
from torch import nn


class SprintAdapter(nn.Module):
    def __init__(self, expert, thigh_gain=1.0, calf_gain=1.0, thigh_bias=0.0,
                 calf_bias=0.0, wheel_gain=1.0, command_gain=1.0, hip_bias=0.0,
                 front_thigh_scale=1.0, rear_thigh_scale=1.0,
                 front_calf_scale=1.0, rear_calf_scale=1.0,
                 front_thigh_bias=0.0, rear_thigh_bias=0.0,
                 front_calf_bias=0.0, rear_calf_bias=0.0,
                 leg_velocity_gain=1.0, action_history_gain=1.0,
                 hip_gain=1.0, wheel_bias=0.0, history_time_scale=1.0,
                 command_ceiling=0.0, command_calibration=None):
        super().__init__()
        if not 0.25 <= history_time_scale <= 2.0:
            raise ValueError("History time scale must be between 0.25 and 2.0")
        self.expert = expert
        self.command_gain = float(command_gain)
        if command_ceiling < 0.0:
            raise ValueError("Command ceiling must be nonnegative; zero leaves it unbounded")
        self.command_ceiling = float(command_ceiling)
        calibration = torch.empty(0,2) if command_calibration is None else torch.tensor(command_calibration,dtype=torch.float32)
        if calibration.numel() and (calibration.ndim != 2 or calibration.shape[1] != 2 or calibration.shape[0] < 2
                or not bool(torch.isfinite(calibration).all())
                or bool(((calibration[1:]-calibration[:-1]) <= 0.).any())):
            raise ValueError("Command calibration needs finite, strictly increasing input/output pairs")
        self.register_buffer("command_calibration", calibration)
        self.action_history_gain = float(action_history_gain)
        self.history_time_scale = float(history_time_scale)
        history_time = (5.0 - (5.0 - torch.arange(6)) * history_time_scale).clamp(0., 5.)
        self.register_buffer("history_lo", history_time.floor().long())
        self.register_buffer("history_hi", history_time.ceil().long())
        self.register_buffer("history_fraction", (history_time - history_time.floor()).reshape(1, 6, 1))
        self.register_buffer("velocity_scale", torch.tensor([leg_velocity_gain] * 3 + [1.0]).repeat(4))
        self.register_buffer("scale", torch.tensor([value for leg in range(4)
            for value in (hip_gain, thigh_gain * (front_thigh_scale if leg < 2 else rear_thigh_scale),
                          calf_gain * (front_calf_scale if leg < 2 else rear_calf_scale), wheel_gain)]))
        # Biases are in radians; the deployment action scale is 0.25 rad/action.
        self.register_buffer("bias", torch.tensor([value for leg, side in enumerate((1, -1, 1, -1))
            for value in (side * hip_bias / .125,
                          (thigh_bias + (front_thigh_bias if leg < 2 else rear_thigh_bias)) / .25,
                          (calf_bias + (front_calf_bias if leg < 2 else rear_calf_bias)) / .25, wheel_bias / 10.)]))

    @torch.jit.export
    def reset(self):
        self.expert.reset()

    def forward(self, obs):
        adjusted = obs.clone()
        if self.history_time_scale != 1.0:
            # Resample available past proprioception; the newest frame stays
            # unchanged. This changes neither the sensor nor policy call rate.
            offset = 18
            for width in [3, 3, 16, 16, 16]:
                block = obs[:, offset:offset + 6 * width].reshape(-1, 6, width)
                mixed = ((1.0 - self.history_fraction) * block[:, self.history_lo]
                         + self.history_fraction * block[:, self.history_hi])
                adjusted[:, offset:offset + 6 * width] = mixed.flatten(1)
                offset += 6 * width
        if self.command_ceiling > 0.0:
            adjusted[:, :18:3].clamp_(max=self.command_ceiling)
        if self.command_calibration.shape[0] > 0:
            command=adjusted[:, :18:3]
            knots=self.command_calibration
            slopes=(knots[1:,1]-knots[:-1,1])/(knots[1:,0]-knots[:-1,0])
            mapped=knots[0,1]+(command-knots[0,0])*slopes[0]
            for i in range(1,knots.shape[0]-1):
                mapped=mapped+(slopes[i]-slopes[i-1])*(command-knots[i,0]).clamp(min=0.)
            adjusted[:, :18:3]=torch.where(command>=knots[-1,0],knots[-1,1],mapped)
        adjusted[:, :18:3] *= self.command_gain
        adjusted[:, 150:246] *= self.velocity_scale.repeat(6)
        adjusted[:, 246:342] *= self.action_history_gain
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
