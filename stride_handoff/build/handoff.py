"""Hand-off wrapper: PR #17 keeps the sprint, the hardened PR #12 champion drives plain 1-7 m/s and launches.

    python stride_handoff/build/handoff.py <fast_pkg> <champ_pkg> <out_pkg> --all --mid_only --ramp 3 --launch_s 1.0

Both nets run every tick and the output crossfades (fade_s) between them. The champion is fed min(cmd, v_hand).
Shipped mode (stride_handoff/build/build.sh): --all gives the champion every plain forward request in (v_lo, v_hand]
(|vy| < 0.1, no pose command); --mid_only leaves every request above v_hand to PR #17, terrain caution included;
--launch_s 1.0 lets the champion launch the first second of a fast request from standstill (Stride's standing launch
self-collides on rocks with payload and tips on grass with 5 kg); --ramp wraps the result in the 3 m/s^2
deceleration ramp. The --latch / --guard_yield / --sw_on modes are the rejected terrain hand-offs above v_hand,
kept so the comparison in stride_handoff/README.md can be rebuilt.
"""

import argparse
import shutil
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "iterations/it24_brake"))
from ramp import CommandRamp  # noqa: E402


class Handoff(torch.nn.Module):
    def __init__(self, fast, champ, v_hand: float, fade_s: float, sw_on: float, all_speeds: bool, v_lo: float,
                 latch: bool = False, retry_s: float = 0.0, hold_only: bool = False,
                 v_latch: float = 0.0, guard_yield: bool = False, mid_only: bool = False,
                 launch_s: float = 0.0):
        super().__init__()
        self.launch_ticks = float(launch_s) / 0.02
        self.register_buffer("moving", torch.zeros(1))  # ticks since the forward request left standstill
        self.mid_only = bool(mid_only)
        self.guard_yield = bool(guard_yield)
        self.v_latch = float(v_latch) if v_latch > 0 else float(v_hand)
        self.hold_only = bool(hold_only)
        self.latch_mode = bool(latch)
        self.retry_ticks = float(retry_s) / 0.02
        self.register_buffer("latch", torch.zeros(1))  # >0: champion latched, counts ticks
        self.fast, self.champ = fast, champ
        self.v_hand, self.sw_on, self.v_lo = float(v_hand), float(sw_on), float(v_lo)
        self.all_speeds = bool(all_speeds)
        self.fade = 0.02 / float(fade_s)
        self.register_buffer("w", torch.ones(1))  # 1 = PR #17, 0 = champion

    @torch.jit.export
    def reset(self):
        self.fast.reset(); self.champ.reset(); self.w.fill_(1.0); self.latch.zero_(); self.moving.zero_()

    def forward(self, obs):
        a_f = self.fast(obs)
        sw = self.fast.fast.m.sprint_weight.reshape(-1)  # set during this tick's forward
        o2 = obs.clone()
        # latched (Stride unsure of the ground): the champion drives at v_latch; state from the previous tick
        cap = torch.where(self.latch > 0, self.v_latch, self.v_hand).reshape(-1, 1)
        o2[:, 0:18:3] = torch.minimum(o2[:, 0:18:3], cap)
        a_c = self.champ(o2)
        cmd = obs[:, 15]
        sprinting = sw > self.sw_on
        if self.latch_mode:
            # take over exactly where PR #17 would cap at 3 m/s: its guard or recovery route at a > v_hand request
            m = self.fast.fast.m
            degraded = m.recovery_hold_ticks.reshape(-1) > 0
            if not self.hold_only:  # guard trips are sudden disturbances (yaw steps, pushes): Stride's own route
                degraded = degraded | (m.guard_ticks.reshape(-1) > 0)
            fast_req = cmd > self.v_hand
            on = (self.latch > 0) | (fast_req & degraded)
            calm = (~degraded) & (m.sprint_score.reshape(-1) > 0.9) & (self.latch >= self.retry_ticks)
            on = on & (cmd > self.v_hand - 0.5)
            if self.retry_ticks > 0:
                on = on & ~calm
            self.latch.copy_(torch.where(on, self.latch + 1.0, 0.0))
            champ = on
            if self.guard_yield:  # rough ground (rocks): Stride's own guarded route is the safer driver
                champ = champ & (m.guard_ticks.reshape(-1) == 0)
        else:
            champ = (cmd > self.v_hand) & ~sprinting
        if self.mid_only:  # above v_hand PR #17 keeps everything, terrain caution included
            champ = torch.zeros_like(champ)
        # standing launch into a fast request: the champion launches (Stride's launch self-collides on rocks + payload)
        self.moving.copy_(torch.where(cmd > 0.5, self.moving + 1.0, 0.0))
        if self.launch_ticks > 0:
            champ = champ | ((self.moving <= self.launch_ticks) & (cmd > self.v_hand))
        if self.all_speeds:
            # PR #17 keeps reverse, sideways, turn-in-place and pose requests, like its own router
            plain = (obs[:, 16].abs() < 0.1) & (obs[:, 357:360].abs().amax(dim=1) == 0.0)
            champ = champ | ((cmd > self.v_lo) & (cmd <= self.v_hand) & plain)
        target = torch.where(champ, 0.0, 1.0)
        self.w.copy_((self.w + (target - self.w).clamp(-self.fade, self.fade)).clamp(0.0, 1.0))
        w = self.w.reshape(-1, 1)
        return w * a_f + (1.0 - w) * a_c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fast"); ap.add_argument("champ"); ap.add_argument("out")
    ap.add_argument("--v_hand", type=float, default=7.0)
    ap.add_argument("--v_lo", type=float, default=1.0)
    ap.add_argument("--fade_s", type=float, default=0.2)
    ap.add_argument("--sw_on", type=float, default=0.5)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--ramp", type=float, default=0.0)
    ap.add_argument("--latch", action="store_true")
    ap.add_argument("--retry_s", type=float, default=0.0)
    ap.add_argument("--hold_only", action="store_true")
    ap.add_argument("--v_latch", type=float, default=0.0)
    ap.add_argument("--guard_yield", action="store_true")
    ap.add_argument("--mid_only", action="store_true")
    ap.add_argument("--launch_s", type=float, default=0.0)
    a = ap.parse_args()
    fast = torch.jit.load(f"{a.fast}/policy.pt"); champ = torch.jit.load(f"{a.champ}/policy.pt")
    m = torch.jit.script(Handoff(fast, champ, a.v_hand, a.fade_s, a.sw_on, a.all, a.v_lo, a.latch, a.retry_s, a.hold_only, a.v_latch, a.guard_yield, a.mid_only, a.launch_s))
    if a.ramp > 0:
        m = torch.jit.script(CommandRamp(m, a.ramp))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    torch.jit.save(m, str(out / "policy.pt"))
    for f in ("deploy.yaml", "agent.yaml"):  # PR #17's contract (vx up to 8.5)
        shutil.copy(f"{a.fast}/{f}", out / f)

    # self-check: below v_hand on a plain request the output is PR #17's exactly (default mode)
    m2 = torch.jit.load(str(out / "policy.pt")); f2 = torch.jit.load(f"{a.fast}/policy.pt")
    m2.reset(); f2.reset()
    o = torch.zeros(1, 360); o[:, 0:18:3] = 3.0; o[:, 36:54] = torch.tensor([0, 0, -1.0]).repeat(6)
    for _ in range(5):
        y, z = m2(o), f2(o)
        assert torch.isfinite(y).all()
    if not a.all:
        assert torch.allclose(y, z, atol=1e-5), (y - z).abs().max()
    print("ok", out)


if __name__ == "__main__":
    main()
