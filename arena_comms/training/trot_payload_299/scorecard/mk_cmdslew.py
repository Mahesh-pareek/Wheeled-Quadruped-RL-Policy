"""Forward-command rise limiter: the net sees its forward command (obs history slots 0,3,...,15, term-major oldest first)
rise at most RATE m/s per second; drops pass through at once. Fixes the free-wheel trot locking into rolling when a large
command arrives at once (wheels reach ~30 rad/s before the legs start stepping). usage: mk_cmdslew.py IN.pt OUT.pt RATE [DT]"""
import sys, os, zipfile, torch
from torch import nn
IN, OUT, RATE = sys.argv[1], sys.argv[2], float(sys.argv[3]); DT = float(sys.argv[4]) if len(sys.argv) > 4 else 0.02
class Slew(nn.Module):
    def __init__(self, p):
        super().__init__(); self.p = p; self.step = RATE * DT
        self.register_buffer("hist", torch.zeros(6)); self.register_buffer("started", torch.zeros(1))
    @torch.jit.export
    def reset(self):
        self.hist.zero_(); self.started.zero_()
    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        v = float(obs[0, 15]); prev = float(self.hist[5])
        if float(self.started.item()) == 0.0:
            prev = min(v, 0.0) if v > 0.0 else v
            self.hist.fill_(prev); self.started.fill_(1.0)
        lim = min(v, prev + self.step) if v > prev and v > 0.0 else v
        self.hist[:5] = self.hist[1:].clone(); self.hist[5] = lim
        o = obs.clone()
        for i in range(6):
            o[0, 3 * i] = self.hist[i]
        return self.p(o)
m = torch.jit.script(Slew(torch.jit.load(IN, map_location="cpu"))); m.save(OUT + ".dbg")
with zipfile.ZipFile(OUT + ".dbg") as zi, zipfile.ZipFile(OUT, "w", zipfile.ZIP_STORED) as zo:
    for f in zi.infolist():
        if not f.filename.endswith(".debug_pkl"): zo.writestr(f, zi.read(f.filename))
os.remove(OUT + ".dbg"); print("ok", RATE, tuple(torch.jit.load(OUT)(torch.zeros(1, 360)).shape))
