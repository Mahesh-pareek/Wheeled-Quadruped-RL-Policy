"""evalest.py <est.pt> <case dir or results dir>...: estimator error vs Mahony on logged runs (offline replay of obs frames)."""
import csv, glob, sys, numpy as np, torch
from torch import nn
src = open(__file__.rsplit("/", 1)[0] + "/train.py").read(); exec(src[src.index("class Est"):src.index("def ang")])
def grav(q):
    w, x, y, z = q.T
    return np.stack([-2 * (x * z - w * y), -2 * (y * z + w * x), -(1 - 2 * (x * x + y * y))], 1)
def ang(a, b): return torch.rad2deg(torch.acos((a * b).sum(-1).clamp(-1, 1)))
ck = torch.load(sys.argv[1], weights_only=False); m = Est(ck["mu"], ck["sd"]); m.load_state_dict(ck["state"]); m.eval()
for d in sys.argv[2:]:
    for f in sorted(glob.glob(f"{d}/**/streams/policy.csv", recursive=True)):
        R = list(csv.DictReader(open(f)))
        o = np.array([[float(r[f"obs_{i}"]) for i in range(60)] for r in R], np.float32)
        g = torch.tensor(grav(np.array([[float(r[k]) for k in ("quat_w", "quat_x", "quat_y", "quat_z")] for r in R], np.float32)))
        with torch.no_grad(): p, _ = m(torch.tensor(o)[None])
        mo = torch.tensor(o[:, 6:9]); mo = mo / mo.norm(dim=-1, keepdim=True); a, b = ang(mo, g), ang(p[0], g)
        print(f"{f.split('/cases/')[0].split('/')[-1]:28s} {f.split('/cases/')[1].split('/')[0][:34]:34s} input-vs-true mean {a.mean():5.2f} max {a.max():5.2f} | est mean {b.mean():5.2f} max {b.max():5.2f}")
