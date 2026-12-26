"""wrap_wheel_cap.py <final.pt> <out.pt> [limit rad/s = 33]: clip the four wheel velocity targets of a built
policy to +-limit. The inner policy keeps seeing its own unclipped last actions, as it does in training, where
the clip sits after the action the observation records."""
import sys

import torch
from torch import nn


class WheelCap(nn.Module):
    def __init__(self, inner, limit: float):
        super().__init__()
        self.inner = inner
        self.bound = float(limit) / 10.0                      # wheel action scale
        self.register_buffer("raw", torch.zeros(6, 4))        # the inner policy's last six wheel actions
        self.register_buffer("idx", torch.tensor([3, 7, 11, 15]))

    @torch.jit.export
    def reset(self):
        self.inner.reset()
        self.raw.zero_()

    def forward(self, obs):
        x = obs.clone()
        last = x[:, 246:342].reshape(6, 16)                   # last_action, six frames, oldest first
        sent = last[:, self.idx]
        # a frame that holds what this layer sent last (a clipped value) gets the raw value back
        clipped = (self.raw.abs() > self.bound) & ((sent - self.raw.clamp(-self.bound, self.bound)).abs() < 1e-5)
        last[:, self.idx] = torch.where(clipped, self.raw, sent)
        x[:, 246:342] = last.reshape(1, 96)
        a = self.inner(x).clone()
        wheel = a[:, self.idx]
        self.raw.copy_(torch.cat([self.raw[1:], wheel], dim=0))
        a[:, self.idx] = wheel.clamp(-self.bound, self.bound)
        return a


if __name__ == "__main__":
    inner = torch.jit.load(sys.argv[1], map_location="cpu")
    limit = float(sys.argv[3]) if len(sys.argv) > 3 else 33.0
    torch.jit.script(WheelCap(inner, limit).eval()).save(sys.argv[2])
    print("wrote", sys.argv[2], "wheel targets clipped to", limit, "rad/s")
