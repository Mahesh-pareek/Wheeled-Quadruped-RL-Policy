"""Self-check a wrapper candidate against its base(s) on recorded backtester traces (arena fixer).

    python -I selfcheck.py guard  <cand policy.pt> <base policy.pt> <case_dir> [...]
    python -I selfcheck.py router <cand policy.pt> <slow policy.pt> <fast policy.pt> <case_dir> [...]

Each trace is first replayed through the base it was recorded with (the first policy for guard; for
router the policy given by the case dir prefix it21b_* -> slow, sv3_* -> fast) and must reproduce the
recorded raw actions exactly. guard: max |cand - base| over ticks where cand.active() is False, and over
the non-calf outputs on all ticks. router: max |cand - slow| where weight()==0 and |cand - fast| where
weight()==1, and the 1-step shape / TorchScript load.
"""
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).parent))
import trace  # noqa: E402


def roll(m, obs, w=False):
    m.reset(); ys, ws = [], []
    with torch.no_grad():
        for o in obs:
            ys.append(m(o[None]))
            if w:
                ws.append(float(m.weight()))
    return torch.cat(ys), torch.tensor(ws)


mode = sys.argv[1]
if mode == "guard":
    cand, base, cases = sys.argv[2], sys.argv[3], sys.argv[4:]
    for c in cases:
        obs, act = trace.load(c)
        b, g = torch.jit.load(base), torch.jit.load(cand)
        yb, _ = roll(b, obs); yg, _ = roll(g, obs)
        assert yg.shape == yb.shape == (len(obs), 16)
        with torch.no_grad():
            A = torch.cat([g.active(o[None], yb[i:i + 1]) for i, o in enumerate(obs)])
        d = (yb - yg).abs()
        nc = [i for i in range(16) if i not in (2, 6, 10, 14)]
        print(f"{Path(c).name}: replay {float((yb - act).abs().max()):.1e} | active {int(A.sum())}/{len(obs)} | "
              f"max|d| inactive {float(d[~A].max()):.1e} | non-calf {float(d[:, nc].max()):.1e}")
else:
    cand, slow, fast, cases = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]
    for c in cases:
        obs, act = trace.load(c)
        r = torch.jit.load(cand)
        yr, w = roll(r, obs, True)
        ys, _ = roll(torch.jit.load(slow), obs); yf, _ = roll(torch.jit.load(fast), obs)
        rec = ys if Path(c).parts[-3].startswith("it21b") else yf
        z, o = w == 0, w == 1
        f = lambda m, x: f"{float(x[m].max()):.1e}" if m.any() else "-"
        print(f"{Path(c).name}: replay {float((rec - act).abs().max()):.1e} | w=0 {int(z.sum())} w=1 {int(o.sum())} "
              f"blend {int((~z & ~o).sum())} / {len(obs)} | |c-slow| at w=0 {f(z, (yr - ys).abs())} | |c-fast| at w=1 {f(o, (yr - yf).abs())}")
