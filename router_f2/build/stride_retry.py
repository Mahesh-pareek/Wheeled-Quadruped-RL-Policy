"""Stride v3 sprint-retry wrapper. Shipped build: --step_warmup 75 --retry_s 1.5 (the defaults).

Stride's low-confidence recovery route: above cmd 7, 10 ticks of filtered sprint score < 0.35 -> 150-tick hold
on the recovery actor capped at 3 m/s; the hold re-arms while the score stays low. The score is an EMA (0.96)
that starts near 0 after a stand or a cruise below 7, so a command step to >7 triggers the hold before the EMA
can rise, and the 3 m/s gait keeps the score low (self-locking: flat 3.7-4.7 m/s). Stride's own guard
(tilt/rate/innovation -> 150 guard ticks, recovery cap 3) is NOT touched.

  --step_warmup N : after the command crosses above recovery_min_speed (from <=), the confidence route is
                    suppressed for N ticks (stock Stride does this only at episode start: warmup_ticks 75).
  --slew A        : (not used) the forward command fed to Stride rises at most A m/s^2.
  --retry_s S     : if the confidence hold has lasted S seconds with the guard quiet the whole time, clear the
                    hold and grant another N-tick window (a sprint retry). 0 disables.
Suppression = zeroing Stride's recovery_score_ticks (and hold, on a retry) before its forward.
"""
import argparse
import shutil
from pathlib import Path

import torch

ap = argparse.ArgumentParser()
ap.add_argument("stride")
ap.add_argument("out")
ap.add_argument("--step_warmup", type=int, default=75)
ap.add_argument("--retry_s", type=float, default=1.5)
ap.add_argument("--slew", type=float, default=0.0,
                help="m/s^2: forward command fed to Stride rises at most this fast (falls instantly); 0 = off")
a = ap.parse_args()


class StrideRetry(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m
        self.vmin = float(m.recovery_min_speed)
        self.win = float(a.step_warmup)
        self.retry = int(round(a.retry_s / 0.02))
        self.register_buffer("prev_cmd", torch.zeros(1))
        self.register_buffer("supp", torch.zeros(1))      # remaining suppression ticks
        self.register_buffer("calm_lock", torch.zeros(1)) # ticks locked by confidence with the guard quiet
        self.register_buffer("retries", torch.zeros(1))
        self.slew = float(a.slew) * 0.02
        self.register_buffer("cs", torch.zeros(1))         # slewed forward command
        self.register_buffer("started", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        c = float(obs[0, 15].item())
        if self.slew > 0.0:
            if float(self.started.item()) == 0.0:
                self.cs.fill_(min(c, 0.0) if c > 0.0 else c)
            cs = float(self.cs.item())
            cs = min(c, cs + self.slew) if c > cs else c
            self.cs.fill_(cs)
            obs = obs.clone()
            obs[:, 0:18:3] = torch.clamp(obs[:, 0:18:3], max=cs)
            c = cs
        self.started.fill_(1.0)
        if c > self.vmin and float(self.prev_cmd.item()) <= self.vmin:
            self.supp.fill_(self.win)
        self.prev_cmd.fill_(c)
        locked = float(self.m.recovery_hold_ticks.item()) > 0.0
        quiet = float(self.m.guard_ticks.item()) == 0.0
        if locked and quiet and c > self.vmin:
            self.calm_lock.add_(1.0)
        else:
            self.calm_lock.zero_()
        if self.retry > 0 and float(self.calm_lock.item()) >= float(self.retry):
            self.m.recovery_hold_ticks.zero_()
            self.supp.fill_(self.win)
            self.calm_lock.zero_()
            self.retries.add_(1.0)
        if float(self.supp.item()) > 0.0:
            self.m.recovery_score_ticks.zero_()
            self.supp.sub_(1.0)
        return self.m(obs)

    @torch.jit.export
    def reset(self):
        self.m.reset()
        self.prev_cmd.zero_()
        self.supp.zero_()
        self.calm_lock.zero_()
        self.retries.zero_()
        self.cs.zero_()
        self.started.zero_()


m = torch.jit.load(str(Path(a.stride) / "policy.pt"), map_location="cpu")
w = torch.jit.script(StrideRetry(m).eval())
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
w.save(str(out / "policy.pt"))
for f in ("deploy.yaml", "agent.yaml"):
    if (Path(a.stride) / f).exists():
        shutil.copy(Path(a.stride) / f, out / f)
print("wrote", out, vars(a))
