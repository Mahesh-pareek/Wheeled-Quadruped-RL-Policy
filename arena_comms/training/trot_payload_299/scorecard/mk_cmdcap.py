"""Forward-command cap (5 Dec): the wrapped policy sees its forward command (obs history slots 0, 3, ..., 15) clipped to at
most CAP m/s, so a higher command drives at the CAP speed and never asks the trot net for the top band where the wheels
pass 35 rad/s. Reverse commands pass through. usage: mk_cmdcap.py IN.pt OUT.pt CAP"""
import sys, os, zipfile, torch
from torch import nn
IN, OUT, CAP = sys.argv[1], sys.argv[2], float(sys.argv[3])
class Cap(nn.Module):
    def __init__(self, p):
        super().__init__(); self.p = p; self.cap = CAP
    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        o = obs.clone()
        for i in range(6):
            o[0, 3 * i] = torch.clamp(o[0, 3 * i], max=self.cap)
        return self.p(o)
m = torch.jit.script(Cap(torch.jit.load(IN, map_location="cpu"))); m.save(OUT + ".dbg")
with zipfile.ZipFile(OUT + ".dbg") as zi, zipfile.ZipFile(OUT, "w", zipfile.ZIP_STORED) as zo:
    for f in zi.infolist():
        if not f.filename.endswith(".debug_pkl"): zo.writestr(f, zi.read(f.filename))
os.remove(OUT + ".dbg"); print("ok", CAP, tuple(torch.jit.load(OUT)(torch.zeros(1, 360)).shape))
