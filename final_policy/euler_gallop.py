"""euler_gallop.py <in policy dir> <out dir> <blend> [clip_i]: the gallop's heading feature fed the Euler yaw rate, as trained
from gallop stage 14 on (XT10_YAW_RATE, initial_iterations/it10_heading/features.py).

The input is hip_clamp.py's output: HipClamp around the gallop's HeadingWrapper (make_submission.py). The output is the same
network and the same hip clamp, with the heading integrator fed
    (1 - blend) * body-z rate + blend * (sin(roll) w_y + cos(roll) w_z) / cos(pitch),
roll and pitch from the newest projected gravity in the observation (Stride's euler_yaw_rate uses the same formula). The gallop
rocks in pitch and roll together, which turns the robot while the body-z rate averages near zero, so a body-z integral never
sees that turn. blend 0 gives the input's actions exactly; blend 1 is what stages 14-18 trained with. clip_i defaults to the
training clip, 1.5 rad.
"""
import os, shutil, sys

import torch

src, out, blend = sys.argv[1], sys.argv[2], float(sys.argv[3])
clip_i = float(sys.argv[4]) if len(sys.argv) > 4 else 1.5


class EulerHeading(torch.nn.Module):
    """HeadingWrapper (initial_iterations/it10_heading/features.py) with the Euler-rate blend. Same state, reset and update rule."""

    def __init__(self, hw, blend: float, clip_i: float):
        super().__init__()
        self.mlp = hw.mlp
        self.hist = int(hw.hist); self.ang_z = int(hw.ang_z); self.cmd_z = int(hw.cmd_z); self.cmd_x = int(hw.cmd_x)
        self.ang_scale = float(hw.ang_scale); self.tau_i = float(hw.tau_i); self.tau_e = float(hw.tau_e)
        self.dt = float(hw.dt); self.si = float(hw.si); self.se = float(hw.se)
        self.gate_v0 = float(hw.gate_v0); self.gate_v1 = float(hw.gate_v1)
        self.blend = float(blend); self.clip_i = float(clip_i)
        self.register_buffer("i", torch.zeros(1)); self.register_buffer("e", torch.zeros(1))
        self.register_buffer("fh", torch.zeros(1, 2 * self.hist)); self.register_buffer("started", torch.zeros(1))

    @torch.jit.export
    def reset(self):
        self.i.zero_(); self.e.zero_(); self.fh.zero_(); self.started.zero_()

    def forward(self, x):
        # Backfilled history (all six gyro frames equal) or first call: start the filters from zero.
        blk = x[0, 18:18 + 3 * self.hist].reshape(self.hist, 3)
        if bool((blk - blk[-1:]).abs().max() == 0.0) or self.started.item() == 0.0:
            self.reset()
        w = x[0, 33:36] / self.ang_scale          # newest gyro frame, rad/s
        wz = w[2]
        if self.blend > 0.0:
            g = x[0, 51:54]                        # newest projected gravity
            rate = -(w[1] * g[1] + w[2] * g[2]) / (g[1] * g[1] + g[2] * g[2]).clamp(min=0.25)
            wz = wz + self.blend * (rate - wz)
        cmd = x[0, self.cmd_z]
        v = torch.linalg.vector_norm(x[0, self.cmd_x:self.cmd_x + 2]).reshape(1)
        if self.gate_v0 <= 0.0:
            gate = torch.ones_like(v)
        else:
            gate = ((v - self.gate_v0) / max(self.gate_v1 - self.gate_v0, 1e-6)).clamp(0.0, 1.0)
        err = gate * (wz - cmd).reshape(1)
        i = (self.i * (1.0 - self.dt / self.tau_i) + err * self.dt).clamp(-self.clip_i, self.clip_i)
        e = self.e + (self.dt / self.tau_e) * (err - self.e)
        self.i.copy_(i); self.e.copy_(e)
        f = torch.stack([self.si * i[0], self.se * e[0]]).reshape(1, 2)
        if self.started.item() == 0.0:
            self.fh.copy_(f.repeat(1, self.hist))
        else:
            self.fh.copy_(torch.cat([self.fh[:, 2:], f], dim=1))
        self.started.fill_(1.0)
        return self.mlp(torch.cat([x, self.fh.expand(x.shape[0], -1)], dim=1))


class Clamp(torch.nn.Module):
    """The hip clamp of hip_clamp.py, around the new heading wrapper."""

    def __init__(self, m, lo, hi):
        super().__init__(); self.m = m
        self.register_buffer("lo", lo.clone()); self.register_buffer("hi", hi.clone())

    @torch.jit.export
    def reset(self):
        self.m.reset()

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a = self.m(obs)
        return torch.maximum(torch.minimum(a, self.hi), self.lo)


inner = torch.jit.load(f"{src}/policy.pt")
w = torch.jit.script(Clamp(EulerHeading(inner.m, blend, clip_i), inner.lo, inner.hi))
os.makedirs(out, exist_ok=True)
for f in os.listdir(src):
    if f != "policy.pt" and os.path.isfile(f"{src}/{f}"):
        shutil.copy(f"{src}/{f}", out)
w.save(f"{out}/policy.pt")
print(f"[euler_gallop] {src} -> {out}: heading integrator on blend {blend} of the Euler yaw rate, clip {clip_i} rad")
