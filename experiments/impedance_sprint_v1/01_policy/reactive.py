"""Standing disturbance assist; original calm posture is retained while quiet."""
import torch
from torch import nn


class ReactiveCalm(nn.Module):
    def __init__(self, base, assist):
        super().__init__()
        self.base, self.assist = base, assist
        self.register_buffer('quiet_ticks', torch.zeros(1))
        self.register_buffer('armed', torch.zeros(1))
        self.register_buffer('weight', torch.zeros(1))
        self.register_buffer('legs', torch.tensor([230+i for i in range(16) if i%4 != 3]))
        self.register_buffer('wheels', torch.tensor([233, 237, 241, 245]))

    @torch.jit.export
    def update_gate(self, obs: torch.Tensor):
        neutral = bool(torch.all(obs[0, 0:18] == 0.)) and bool(torch.all(obs[0, 342:360] == 0.))
        gyro = obs[0, 33:36] / .25
        quiet = bool(gyro.norm() < .3) and bool(obs[0, self.legs].abs().mean()/.05 < .5) \
            and bool(obs[0, self.wheels].abs().max()/.05 < .5) and bool(obs[0, 51:53].norm() < .3)
        if not neutral:
            self.quiet_ticks.zero_(); self.armed.zero_()
        elif float(self.armed.item()) == 0.:
            if quiet:
                self.quiet_ticks.add_(1.)
            else:
                self.quiet_ticks.zero_()
            if float(self.quiet_ticks.item()) >= 75.:
                self.armed.fill_(1.)
        # These endpoints are existing PR44 thresholds: .3rad/s quiet gyro,
        # and the roll rate that reaches SlowNet's 1.0 disturbance onset.
        f = min(max((abs(float(gyro[0].item()))-.3)/(1./.7-.3), 0.), 1.)
        w = f*f*(3.-2.*f) if float(self.armed.item()) > 0. else 0.
        self.weight.fill_(w)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a, b = self.base(obs), self.assist(obs)
        self.update_gate(obs)
        w = float(self.weight.item())
        if w == 0.:
            return a
        if w == 1.:
            return b
        return (1.-w)*a+w*b

    @torch.jit.export
    def tick(self, obs: torch.Tensor):
        # Match the latest PR44's own scalar heading ticks exactly.
        self.base.tick(obs); self.assist.tick(obs)
        self.update_gate(obs)

    @torch.jit.export
    def reset(self):
        self.base.reset(); self.assist.reset()
        self.quiet_ticks.zero_(); self.armed.zero_(); self.weight.zero_()
