"""Brake-only forward-command shaping around a whole deploy policy.pt (method B, arena r6).

    python -I cmd_shape.py <base_dir> <out_dir> --decel 3.0 [--span 2.4]

Cause (fixer r6 smoke, champion outer-router build, laptop): on a forward-command step DOWN the champion's Stride branch
brakes at ~5-6 m/s^2 (4 -> 0 with 10 kg: vx 3.87 -> 0.91 in 0.5 s, pitch +38 deg, FL_hip|FL_calf self-contact at
6.53 s, no shove; L3 handover_brake30 t001: 3.1 -> 0.45 in 0.5 s, pitch +27 deg when the 400 N shove lands -> fall).
The wrapper hands the policy a forward command that falls at most --decel m/s^2 (all 6 history frames of cmd_x are
rewritten from its own buffer, so the policy sees a consistent ramp). Command steps UP pass through unchanged, so
a dash or a start is bit-identical to the base. vy, wz, pose and every other input are untouched.

State: shaped cmd_x history (6 frames). It restarts from the observation's own command history when the history is
backfilled (all 6 joint_pos frames identical, same test as the router) or on the first call, and on reset().
Non-finite / out-of-range commands are passed through unchanged (the base's input clip handles them).
reset() and weight() are forwarded.
"""
import argparse
import shutil
from pathlib import Path

import torch
import yaml

ap = argparse.ArgumentParser()
ap.add_argument("base"); ap.add_argument("out")
ap.add_argument("--decel", type=float, default=3.0, help="max fall rate of the forward command, m/s^2")
ap.add_argument("--span", type=float, default=1e9,
                help="the ramp never sits more than this above the raw command (m/s): on a step down the shaped command "
                     "first jumps to raw + span, so a ramp lasts at most span/decel s (a stress-corner robot that never "
                     "reached the old command is not kept cruising by a long ramp from it)")
ap.add_argument("--floor", type=float, default=-1e9,
                help="once the shaped command is at or below this (m/s) the raw command passes through (no ramp in the slow-net band)")
ap.add_argument("--gate", type=float, default=-1e9,
                help="ramp only brakes that start above this (m/s); a brake starting at or below it passes raw, all the way down")
a = ap.parse_args()
base, out = Path(a.base), Path(a.out)
d = yaml.safe_load(open(base / "deploy.yaml"))
H = int(d["history_size"])
assert H == 6 and d["history_layout"] == "term_major_oldest_first" and int(d["num_one_step_obs"]) == 60
assert [o["name"] for o in d["observations"]][0] == "velocity_commands"
VX = [o for o in [d["twist_command"]["lin_vel_x"]]][0]
JP0 = H * 9                      # joint_pos block (after cmd 3, ang_vel 3, gravity 3 per frame)


class BrakeShape(torch.nn.Module):
    def __init__(self, inner):
        super().__init__()
        self.inner = inner
        self.dv = float(a.decel) * float(d["policy_dt"])
        self.span = float(a.span)
        self.floor = float(a.floor)
        self.gate = float(a.gate)
        self.register_buffer("rampon", torch.ones(1))
        self.vlo = float(VX[0]); self.vhi = float(VX[1])
        self.H = H
        self.jp_lo = JP0
        self.jp_hi = JP0 + H * 16
        self.register_buffer("hist", torch.zeros(H))
        self.register_buffer("started", torch.zeros(1))
        self.register_buffer("act", torch.zeros(1))      # 1 if the last call rewrote the command

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        raw = obs[0, 0:3 * self.H:3]
        c = float(raw[-1].item())
        blk = obs[:, self.jp_lo:self.jp_hi].reshape(-1, self.H, 16)
        backfill = bool(torch.max(torch.abs(blk - blk[:, -1:, :])) == 0)
        finite = bool(torch.isfinite(raw).all()) and self.vlo <= c <= self.vhi
        if backfill or float(self.started.item()) == 0.0 or not finite:
            self.hist.copy_(raw if finite else torch.full_like(self.hist, c if finite else 0.0))
            self.started.fill_(1.0 if finite else 0.0)
            self.act.fill_(0.0)
            return self.inner(obs)
        prev = float(self.hist[-1].item())
        last_raw = float(raw[-2].item())
        if c < prev and abs(prev - last_raw) < 1e-6:   # a new brake starts from an unshaped command
            self.rampon.fill_(1.0 if prev > self.gate else 0.0)
        s = c if c >= prev else max(c, min(prev - self.dv, c + self.span))
        if s <= self.floor or float(self.rampon.item()) == 0.0:
            s = c
        self.hist.copy_(torch.cat([self.hist[1:], torch.full_like(self.hist[:1], s)]))
        if bool(torch.equal(self.hist, raw)):
            self.act.fill_(0.0)
            return self.inner(obs)
        self.act.fill_(1.0)
        o = obs.clone()
        o[0, 0:3 * self.H:3] = self.hist
        return self.inner(o)

    @torch.jit.export
    def active(self) -> torch.Tensor:
        return self.act

    @torch.jit.export
    def shaped(self) -> torch.Tensor:
        return self.hist[-1:]

    @torch.jit.export
    def weight(self) -> torch.Tensor:
        return self.inner.weight()

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0)
        self.act.fill_(0.0)
        self.rampon.fill_(1.0)
        self.inner.reset()


inner = torch.jit.load(str(base / "policy.pt"), map_location="cpu")
m = torch.jit.script(BrakeShape(inner).eval())
out.mkdir(parents=True, exist_ok=True)
m.save(str(out / "policy.pt"))
for f in ("deploy.yaml", "agent.yaml"):
    if (base / f).exists():
        shutil.copy(base / f, out / f)
print("wrote", out / "policy.pt", vars(a))
