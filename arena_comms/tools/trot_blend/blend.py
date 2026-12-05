"""blend.py: the trot net between the r51 tree's slow / gallop part and its fast branch.

    python -I blend.py R51.pt TROT.pt OUT.pt [--up1 3.3 --dn1 3.0 --up2 6.0 --dn2 5.5 --fade 0.4 --ramp 1.0 --hold 3.5]

Three copies tick every step and their actions are cross-faded (FADE s, linear):
  band 0  r51 tree (slow nets, gallop), fed the forward command clipped to the ramped command, so a sudden 7 from
          standstill does not send its own router straight to the sprint
  band 1  the trot net (its policy.pt keeps its own cap and 1.0 m/s/s slew)
  band 2  r51 tree, raw command (fast branch: robust -> sprint from 6.0, sprint above 6.25)
Bands are chosen on the ramped forward command v_r (rises at most RAMP m/s/s, falls at once), with hysteresis:
0 -> 1 at UP1, 1 -> 0 at DN1, 1 -> 2 at UP2, 2 -> 1 at DN2. The difference to pc-b's mk_band3b.py: that one switches on
the raw command, so a sudden 0 -> 7 jumps straight to band 2 and the trot never drives the acceleration.
Brake hold (as mk_band3b): after the command drops out of band 2, band 2 keeps control until the wheel-rim speed
(mean |wheel rad/s| x 0.086 m) is below HOLD m/s.
Observation layout (deploy.yaml, term-major, oldest first): command vx of frame k at 3k (k = 0..5, newest 15);
wheel velocities (scaled 0.05) at 230:246, every 4th from 233.
"""
import argparse, os, zipfile
import torch
from torch import nn


class TrotBlend(nn.Module):
    def __init__(self, a, b, c, up1: float, dn1: float, up2: float, dn2: float, fade: float, ramp: float, hold: float):
        super().__init__()
        self.a, self.b, self.c = a, b, c
        self.up1, self.dn1, self.up2, self.dn2 = up1, dn1, up2, dn2
        self.step = 0.02 / fade
        self.rise = ramp * 0.02
        self.hold = hold
        self.register_buffer("sel", torch.zeros(1))
        self.register_buffer("wb", torch.zeros(1))
        self.register_buffer("wc", torch.zeros(1))
        self.register_buffer("vr", torch.zeros(1))
        self.register_buffer("hist", torch.zeros(6))      # ramped command of the last 6 frames, oldest first
        self.register_buffer("started", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        v = float(obs[0, 15])
        first = float(self.started.item()) == 0.0
        vr = float(self.vr.item())
        vr = v if first else (min(v, vr + self.rise) if v > vr else v)
        self.vr.fill_(vr)
        if first:
            self.hist.fill_(vr)
        else:
            self.hist.copy_(torch.cat([self.hist[1:], torch.full((1,), vr)]))
        oa = obs.clone()
        for k in range(6):                                  # band 0 sees min(raw, ramped) per frame
            oa[0, 3 * k] = torch.minimum(obs[0, 3 * k], self.hist[k])
        xa = self.a(oa)
        xb = self.b(obs)
        xc = self.c(obs)
        s = int(self.sel.item())
        vrim = float(obs[0, 230:246][[3, 7, 11, 15]].abs().mean()) / 0.05 * 0.086
        u = vr
        if s == 2 and u < self.dn2 and vrim > self.hold:
            u = self.up2                                    # brake hold on the fast branch
        if u >= self.up2:
            s = 2
        elif u >= self.up1 and s == 0:
            s = 1
        elif u <= self.dn1:
            s = 0
        elif u <= self.dn2 and s == 2:
            s = 1
        self.sel.fill_(float(s))
        tb = 1.0 if s == 1 else 0.0
        tc = 1.0 if s == 2 else 0.0
        if first:
            self.wb.fill_(tb); self.wc.fill_(tc); self.started.fill_(1.0)
        else:
            wb = float(self.wb.item()); wc = float(self.wc.item())
            wb = min(wb + self.step, tb) if tb > wb else max(wb - self.step, tb)
            wc = min(wc + self.step, tc) if tc > wc else max(wc - self.step, tc)
            self.wb.fill_(wb); self.wc.fill_(wc)
        wb = float(self.wb.item()); wc = float(self.wc.item())
        wa = max(0.0, 1.0 - wb - wc)
        return xa * wa + xb * wb + xc * wc


def save_stripped(m, out):
    """Save TorchScript without .debug_pkl members (they record local file paths)."""
    tmp = out + ".dbg"
    m.save(tmp)
    with zipfile.ZipFile(tmp) as zi, zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as zo:
        for info in zi.infolist():
            if not info.filename.endswith(".debug_pkl"):
                zo.writestr(info, zi.read(info.filename), compress_type=zipfile.ZIP_STORED)
    os.remove(tmp)


def build(r51, trot, out, up1=3.3, dn1=3.0, up2=6.0, dn2=5.5, fade=0.4, ramp=1.0, hold=3.5):
    load = lambda p: torch.jit.load(p, map_location="cpu")
    m = torch.jit.script(TrotBlend(load(r51), load(trot), load(r51), up1, dn1, up2, dn2, fade, ramp, hold))
    save_stripped(m, out)
    m2 = torch.jit.load(out)
    assert tuple(m2(torch.zeros(1, 360)).shape) == (1, 16)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("r51"); ap.add_argument("trot"); ap.add_argument("out")
    for k, d in (("up1", 3.3), ("dn1", 3.0), ("up2", 6.0), ("dn2", 5.5), ("fade", 0.4), ("ramp", 1.0), ("hold", 3.5)):
        ap.add_argument(f"--{k}", type=float, default=d)
    a = ap.parse_args()
    build(a.r51, a.trot, a.out, a.up1, a.dn1, a.up2, a.dn2, a.fade, a.ramp, a.hold)
    print("ok", a.out)
