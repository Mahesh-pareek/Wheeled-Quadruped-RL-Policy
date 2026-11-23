"""Torque clamp on the measured leg-actuator curve, wrapped around a finished policy (no learned net, no training).

  python -I speed_bands/build/clamp/clamp.py <base policy.pt> <deploy.yaml> <consts.json> <out_dir> --cap 1.0

Every policy step the PD target of each leg joint is moved, if needed, so the torque it asks for at the current joint
angle and speed, tau = kp (target - q) - kd dq, stays inside the bench-measured actuator window:
    hip/thigh, driving side: min(38.71, 53.34 - 0.9759 w - 0.04997 w^2) N.m, zero above 24.3 rad/s
    calf (knee): the same curve with torque x2 and speed /2 (2:1 linkage; not measured on the knee itself)
    braking side: flat at the plateau (no bench data)        wheels: the simulator's own motor law
    margin = (1 - cap) * plateau, so --cap 1.0 clamps exactly to the curve.
The clamp holds at the instant it runs; within the 20 ms step q and dq move, so the torque can still drift past the
curve (mostly the calves at touchdown). See speed_bands/README.md.

The base runs isolated (it sees its own raw outputs as last_action, see actcore.Isolate): the simulator writes the
clamped action into last_action, which the base never produced.
"""
import argparse, json, shutil, sys
from pathlib import Path

import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from actcore import ActCore, Isolate  # noqa: E402


class BenchCore(ActCore):
    """Backstop window from the bench-measured actuator curve instead of the simulator's straight line.
    hip/thigh driving: min(38.71, 53.34 - 0.9759 w - 0.04997 w^2), zero above 24.3 rad/s; knee = torque x2, speed /2.
    Braking side (no data): flat at the plateau. Wheels keep the simulator's law. margin = (1 - cap) * plateau."""

    def __init__(self, c: dict, cap: float, calf_cap: float):
        super().__init__(c, cap=cap, calf_cap=calf_cap)
        kn = torch.tensor([2.0 if "calf" in n else 1.0 for n in c["joint_names"]])
        self.register_buffer("kn", kn)
        self.register_buffer("legs", torch.tensor(["wheel" not in n for n in c["joint_names"]]))
        caps = torch.tensor([calf_cap if (calf_cap >= 0 and "calf" in n) else cap for n in c["joint_names"]])
        self.register_buffer("bmargin", (1.0 - caps) * 38.71 * kn)

    def window(self, dq: torch.Tensor):
        v = torch.maximum(torch.minimum(dq, self.vcorner), -self.vcorner)          # simulator law (wheels)
        hi_s = torch.minimum(self.sat * (1.0 - v / self.vnl), self.effort) - self.margin
        lo_s = torch.maximum(self.sat * (-1.0 - v / self.vnl), -self.effort) + self.margin
        w = torch.abs(dq) * self.kn
        drive = torch.clamp(torch.minimum(torch.full_like(w, 38.71), 53.34 - 0.9759 * w - 0.04997 * w * w), min=0.0)
        drive = torch.where(w > 24.3, torch.zeros_like(w), drive) * self.kn
        top = 38.71 * self.kn
        hi = torch.where(dq >= 0, drive, top) - self.bmargin
        lo = torch.where(dq >= 0, -top, -drive) + self.bmargin
        return torch.where(self.legs, lo, lo_s), torch.where(self.legs, hi, hi_s)


class SoftBackstop(nn.Module):
    def __init__(self, base, core: ActCore, alpha: float):
        super().__init__()
        self.base = base
        self.core = core
        self.alpha = float(alpha)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a = self.base(obs)
        b = self.core.backstop(obs, a)
        return a + self.alpha * (b - a)

    @torch.jit.export
    def reset(self):
        self.base.reset()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("base"); p.add_argument("deploy"); p.add_argument("consts"); p.add_argument("out")
    p.add_argument("--cap", type=float, default=1.0)
    a = p.parse_args()
    c = json.load(open(a.consts))
    core = BenchCore(c, a.cap, a.cap)
    core.margin.copy_((1.0 - a.cap) * core.sat)   # simulator-law margin, used for the wheels only
    core.mlp = nn.Sequential()                    # the backstop never calls ActCore's net: drop it from the export
    base = Isolate(torch.jit.load(a.base, map_location="cpu"))
    s = torch.jit.script(SoftBackstop(base, core.eval(), 1.0))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    s.save(f"{a.out}/policy.pt")
    shutil.copy(a.deploy, f"{a.out}/deploy.yaml")
    print(f"wrote {a.out}/policy.pt cap={a.cap}")


if __name__ == "__main__":
    main()
