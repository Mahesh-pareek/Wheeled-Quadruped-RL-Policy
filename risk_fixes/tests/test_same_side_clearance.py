"""same_side_pairs gaps equal the same pairs taken from the full (mj_geomDistance-checked) pair list."""
import os
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "motor_curve_sprint/training"))
from iterations import self_clearance as sc

ss = sc.same_side_pairs()
assert len(ss) == 32 and len(set(ss)) == 32
full = sc.pair_names()
assert all(p in full for p in ss), "same-side pairs must be a subset of the backtester's clearance pairs"
names = sorted({n for p in full for n in p})
torch.manual_seed(0)
pos = torch.randn(64, len(names), 3) * 0.15
mat = torch.linalg.qr(torch.randn(64, len(names), 3, 3))[0]
g_full = sc.Clearance(names, pairs=full).gaps(pos, mat)
g_ss = sc.Clearance(names, pairs=ss).gaps(pos, mat)
cols = [full.index(p) for p in ss]
err = (g_full[:, cols] - g_ss).abs().max().item()
assert err < 1e-5, err
print("ok", len(ss), "pairs, max diff", err)

# hand-built: FR and RR wheels side by side in one plane, centres 0.20 m apart -> gap 0.20 - 2 * 0.086 = 0.028 m
pair = [("FR_wheel_collision", "RR_wheel_collision")]
wn = ["FR_wheel_collision", "RR_wheel_collision"]
eye = torch.eye(3).expand(2, 2, 3, 3)
p = torch.zeros(2, 2, 3); p[0, 1, 0] = 0.20; p[1, 1, 0] = 0.40   # env 0 near strike, env 1 well clear
g = sc.Clearance(wn, pairs=pair).gaps(p, eye)
assert abs(g[0, 0].item() - 0.028) < 2e-3 and abs(g[1, 0].item() - 0.228) < 2e-3, g
pen = ((sc.D0_SS - g) / sc.SCALE).clamp(min=0.0, max=sc.CAP).sum(-1)
assert abs(pen[0].item() - 2.2) < 0.2 and pen[1].item() == 0.0, pen
assert sc.W_SS == 0 or os.environ.get("XTC_W_SS"), "knob off by default"
print("ok hand-built gap", round(g[0, 0].item(), 4), "penalty", round(pen[0].item(), 2), "/ clear", pen[1].item())
