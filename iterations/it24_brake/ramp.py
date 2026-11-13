"""Deploy-side deceleration limit on the forward command (no retraining).

    .venv/bin/python iterations/it24_brake/ramp.py <src_pkg> <out_pkg> --decel 3.0

Training only ever moves the command +-1 m/s per resample, so a stick release
from 7 m/s (command 7 -> 0 in one step) is outside the training distribution;
the champion answers it with a 1.5-1.7x calf spike 0.2 s later. This wraps a
packaged policy.pt so the vx the policy SEES falls toward the stick at most
``decel`` m/s^2 whenever |vx| would shrink (or cross zero). Raising |vx| passes
through untouched, so launch and the dash are bit-identical.

The ramp state is rebuilt from the raw stick whenever the observation history
is backfilled (episode start), the same reset rule as the heading integrator.
"""

import argparse
import shutil
import sys
from pathlib import Path

import torch
import yaml

DT = 0.02
HIST = 6


class CommandRamp(torch.nn.Module):
    def __init__(self, inner, decel: float):
        super().__init__()
        self.inner = inner
        self.step_max = float(decel) * DT
        self.hist = HIST
        self.register_buffer("cf", torch.zeros(1))
        self.register_buffer("h", torch.zeros(HIST))
        self.register_buffer("started", torch.zeros(1))

    @torch.jit.export
    def reset(self):
        self.cf.zero_(); self.h.zero_(); self.started.zero_()
        self.inner.reset()

    def forward(self, x):
        blk = x[0, 18:18 + 3 * self.hist].reshape(self.hist, 3)
        backfill = bool((blk - blk[-1:]).abs().max() == 0.0)
        raw = x[0, 3 * (self.hist - 1)].reshape(1)
        if backfill or self.started.item() == 0.0:
            self.cf.copy_(raw)
            self.h.copy_(x[0, 0:3 * self.hist:3])
        else:
            cf = self.cf
            if bool((raw * cf >= 0.0).all()) and bool((raw.abs() >= cf.abs()).all()):
                cf = raw
            else:
                cf = cf + (raw - cf).clamp(-self.step_max, self.step_max)
            self.cf.copy_(cf)
            self.h.copy_(torch.cat([self.h[1:], cf]))
        self.started.fill_(1.0)
        y = x.clone()
        y[:, 0:3 * self.hist:3] = self.h
        return self.inner(y)


def _selfcheck(mod, decel):
    """Full stick for 1 s, then release: seen vx must fall at exactly decel."""
    mod.reset()
    x = torch.zeros(1, 360)
    x[0, 18:36] = torch.arange(18.0) * 1e-3   # non-backfilled history
    for k in range(60):
        x[0, 0:18:3] = 7.0 if k < 50 else 0.0
        x[0, 18:36] += 1e-3
        mod(x)
    want = 7.0 - 10 * decel * DT
    assert abs(float(mod.cf[0]) - want) < 1e-5, (float(mod.cf[0]), want)
    mod.reset()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--decel", type=float, default=3.0)
    a = ap.parse_args()
    src, out = Path(a.src), Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} exists")
    shutil.copytree(src, out)
    inner = torch.jit.load(str(src / "policy.pt"))
    mod = torch.jit.script(CommandRamp(inner, a.decel).eval())
    _selfcheck(mod, a.decel)
    mod.save(str(out / "policy.pt"))
    d = yaml.safe_load(open(out / "deploy.yaml"))
    d.setdefault("policy_state", {})["command_ramp"] = {
        "decel_mps2": a.decel, "applies_to": "lin_vel_x when |vx| shrinks or crosses 0",
        "reset": "same as heading_integrator (backfilled history)"}
    yaml.safe_dump(d, open(out / "deploy.yaml", "w"), sort_keys=False)
    print(f"[ramp] {out}/policy.pt decel {a.decel} m/s^2")
    sys.exit(0)
