"""Sprint residual: final.pt + a bounded linear state-feedback residual that is active only while Stride's sprint expert
drives. Zero weights = PR #17 exactly (bit-identical actions).

    a = base(obs) + g * L * tanh( W @ ((phi(obs) - mu) / sd) + b ) / ... (elementwise, per action limit L)
    g = clamp((cmd_vx - 7.5) / 0.5, 0, 1) * sprint_weight * (no recovery hold) * (router on the fast net)

phi(obs) = newest frame of: gyro (3), projected gravity (3), joint_pos_rel (16), joint_vel_rel (16), last_action (16) = 54
plus a constant 1 (bias column). W is 16 x 55. Units: raw policy actions (legs: x0.125/0.25 rad, wheels: x10 rad/s).
The residual is computed after the base forward, so it reads the base's freshly updated arbitration state.
"""
from __future__ import annotations

import torch

H = 6
# term starts (term-major, oldest-first, 6 frames): vel_cmd 0, gyro 18, grav 36, jpos 54, jvel 150, last_act 246, pose 342
NEWEST = ([18 + 5 * 3 + i for i in range(3)] + [36 + 5 * 3 + i for i in range(3)] +
          [54 + 5 * 16 + i for i in range(16)] + [150 + 5 * 16 + i for i in range(16)] +
          [246 + 5 * 16 + i for i in range(16)])
NF = len(NEWEST) + 1   # + bias
NA = 16


class SprintResidual(torch.nn.Module):
    def __init__(self, base, W, mu, sd, limit, gate_lo: float = 7.5, gate_span: float = 0.5):
        super().__init__()
        self.register_buffer("gate_lo", torch.tensor([float(gate_lo)]))      # residual ramps in from gate_lo ...
        self.register_buffer("gate_span", torch.tensor([float(gate_span)]))  # ... to gate_lo + gate_span (full)
        self.base = base
        self.register_buffer("W", W.float().clone())               # (16, NF)
        self.register_buffer("mu", mu.float().clone())             # (NF-1,)
        self.register_buffer("sd", sd.float().clone())             # (NF-1,)
        self.register_buffer("limit", limit.float().clone())       # (16,)
        self.register_buffer("idx", torch.tensor(NEWEST, dtype=torch.long))
        self.register_buffer("gate_last", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a = self.base(obs)
        tr = self.base.m.fast.m
        cmd = obs[:, 15]
        g = torch.clamp((cmd - self.gate_lo) / self.gate_span, 0.0, 1.0) * tr.sprint_weight
        g = g * (tr.recovery_hold_ticks <= 0.0).to(g.dtype) * (tr.guard_ticks <= 0.0).to(g.dtype)
        g = g * self.base.m.w_last.reshape(-1)[0:1]               # router weight on the fast net (1 = Stride drives)
        self.gate_last.copy_(g.reshape(-1)[0:1])
        x = torch.clamp((obs.index_select(1, self.idx) - self.mu) / self.sd, -5.0, 5.0)
        x = torch.cat([x, torch.ones_like(x[:, :1])], dim=1)
        r = self.limit * torch.tanh(x @ self.W.t())
        return a + g.reshape(-1, 1) * r

    @torch.jit.export
    def reset(self):
        self.base.reset()
        self.gate_last.zero_()

    @torch.jit.export
    def weight(self) -> torch.Tensor:
        return self.base.weight()


def build(base_pt, out_pt, W, mu, sd, limit, gate_lo=7.5, gate_span=0.5):
    base = torch.jit.load(str(base_pt), map_location="cpu")
    m = torch.jit.script(SprintResidual(base, torch.as_tensor(W), torch.as_tensor(mu), torch.as_tensor(sd),
                                        torch.as_tensor(limit), gate_lo, gate_span).eval())
    m.save(str(out_pt))
    return out_pt


DEFAULT_LIMIT = [0.4, 0.8, 0.8, 1.0] * 4   # raw-action units: hip 0.05 rad, thigh/calf 0.2 rad, wheel 10 rad/s
