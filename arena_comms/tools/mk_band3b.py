"""Three-band switch: net A below band 1, net B (braked-wheel trot) in band 2, net C (sprint tree) above.
All three tick every step. Hysteresis on the newest forward command obs[15]: A->B at UP1, back at DN1; B->C at UP2, back at DN2.
Linear cross-fade of the whole action over FADE seconds.
usage: mk_band3b.py A.pt B.pt C.pt OUT.pt UP1 DN1 UP2 DN2 FADE [RAMP] [HOLD2]
4 Dec b: brake hold -- the sprint tree (C) keeps driving after the command drops until the wheel-rim speed
(mean |wheel rad/s| x 0.086 m) is below HOLD2 m/s (default 3.5), so a brake from top speed is done by the sprint tree."""
import sys, torch
from torch import nn
A, B, C, OUT = sys.argv[1:5]; UP1, DN1, UP2, DN2, FADE = map(float, sys.argv[5:10])
RAMP = float(sys.argv[10]) if len(sys.argv) > 10 else 0.0
HOLD2 = float(sys.argv[11]) if len(sys.argv) > 11 else 3.5   # s: wheel target ramp from entry speed to 0 in band 2 (0 = off)

class Band3(nn.Module):
    def __init__(self, a, b, c):
        super().__init__()
        self.a, self.b, self.c = a, b, c
        self.up1, self.dn1, self.up2, self.dn2, self.step = UP1, DN1, UP2, DN2, 0.02 / FADE
        self.register_buffer("sel", torch.zeros(1)); self.register_buffer("wb", torch.zeros(1))
        self.register_buffer("wc", torch.zeros(1)); self.register_buffer("started", torch.zeros(1))
        self.ramp = RAMP; self.hold2 = HOLD2; self.register_buffer("w0", torch.zeros(1, 4)); self.register_buffer("tin", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        xa = self.a(obs); xb = self.b(obs); xc = self.c(obs)
        v = float(obs[0, 15]); s = int(self.sel.item())
        vr = float(obs[0, 230:246][[3, 7, 11, 15]].abs().mean()) / 0.05 * 0.086
        if s == 2 and v < self.dn2 and vr > self.hold2: v = self.up2   # brake hold on the sprint tree
        if v >= self.up2: s = 2
        elif v >= self.up1 and s == 0: s = 1
        elif v <= self.dn1: s = 0
        elif v <= self.dn2 and s == 2: s = 1
        if s == 1 and int(self.sel.item()) != 1:      # entering the trot band: remember the wheel speeds [rad/s]
            self.w0.copy_(obs[0, 230:246][[3, 7, 11, 15]].unsqueeze(0) / 0.05); self.tin.fill_(0.0)
        if s == 1:
            self.tin.add_(0.02)
        self.sel.fill_(float(s))
        if self.ramp > 0.0:
            k = max(0.0, 1.0 - float(self.tin.item()) / self.ramp)
            xb = xb.clone(); xb[0, 3] = self.w0[0, 0] * k / 10.0; xb[0, 7] = self.w0[0, 1] * k / 10.0
            xb[0, 11] = self.w0[0, 2] * k / 10.0; xb[0, 15] = self.w0[0, 3] * k / 10.0
        tb = 1.0 if s == 1 else 0.0; tc = 1.0 if s == 2 else 0.0
        first = float(self.started.item()) == 0.0
        if first:
            self.wb.fill_(tb); self.wc.fill_(tc); self.started.fill_(1.0)
        else:
            wb = float(self.wb.item()); wc = float(self.wc.item())
            wb = min(wb + self.step, tb) if tb > wb else max(wb - self.step, tb)
            wc = min(wc + self.step, tc) if tc > wc else max(wc - self.step, tc)
            self.wb.fill_(wb); self.wc.fill_(wc)
        wb = float(self.wb.item()); wc = float(self.wc.item()); wa = max(0.0, 1.0 - wb - wc)
        return xa * wa + xb * wb + xc * wc

m = torch.jit.script(Band3(*(torch.jit.load(p, map_location="cpu") for p in (A, B, C))))
m.save(OUT + ".dbg")
import os, zipfile   # strip TorchScript debug info (it records local file paths) before sharing
with zipfile.ZipFile(OUT + ".dbg") as zi, zipfile.ZipFile(OUT, "w", zipfile.ZIP_STORED) as zo:
    for info in zi.infolist():
        if not info.filename.endswith(".debug_pkl"):
            zo.writestr(info, zi.read(info.filename), compress_type=zipfile.ZIP_STORED)
os.remove(OUT + ".dbg")
m2 = torch.jit.load(OUT); print("ok", tuple(m2(torch.zeros(1, 360)).shape))
