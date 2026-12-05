"""train.py <out.pt> <data dir>... : GRU tilt estimator (environment: STEPS = training steps, HOLD = optional folder of
held-out back-tester results whose streams/policy.csv are scored at the end). Per step it reads the 60-value observation frame the policy sees
(Mahony gravity in it) and predicts the true projected gravity: g = normalize(g_mahony + head(GRU(frame))).
Episodes = streams/policy.csv of each case (obs_0..59, quat_* = true attitude). Validation = every 5th case."""
import csv, glob, math, random, sys
import numpy as np, torch
from torch import nn
torch.set_num_threads(6)
out, dirs = sys.argv[1], sys.argv[2:]
def grav(q):  # body-frame gravity direction from the true quaternion (w, x, y, z)
    w, x, y, z = q.T
    return np.stack([-2 * (x * z - w * y), -2 * (y * z + w * x), -(1 - 2 * (x * x + y * y))], 1)
eps = []
for d in dirs:
    for f in sorted(glob.glob(f"{d}/**/streams/ep.npz", recursive=True)):
        z = np.load(f); o, q = z["obs"], z["quat"]
        if len(o) < 120: continue
        eps.append((f, o, grav(q).astype(np.float32)))
print(f"{len(eps)} episodes, {sum(len(e[1]) for e in eps)} steps", flush=True)
val = eps[::5]; tr = [e for i, e in enumerate(eps) if i % 5]
allo = np.concatenate([e[1] for e in tr]); mu, sd = allo.mean(0), allo.std(0) + 1e-3
class Est(nn.Module):
    def __init__(self, mu, sd, h=64):
        super().__init__()
        self.register_buffer("mu", torch.tensor(mu)); self.register_buffer("sd", torch.tensor(sd))
        self.gru = nn.GRU(60, h, batch_first=True); self.head = nn.Sequential(nn.Linear(h + 60, 64), nn.ELU(), nn.Linear(64, 3))
        nn.init.zeros_(self.head[2].weight); nn.init.zeros_(self.head[2].bias)
    def forward(self, o, h0=None):
        x = (o - self.mu) / self.sd
        y, h = self.gru(x, h0)
        g = o[..., 6:9] + self.head(torch.cat([y, x], -1))
        return g / g.norm(dim=-1, keepdim=True).clamp_min(1e-6), h
def ang(a, b): return torch.rad2deg(torch.acos((a * b).sum(-1).clamp(-1, 1)))
m = Est(mu, sd); opt = torch.optim.Adam(m.parameters(), 2e-3); W, BURN, B = 300, 100, 64
def batch(E):
    xs, ys, ms = [], [], []
    for _ in range(B):
        _, o, g = random.choice(E)
        if len(o) <= W: s = 0; o2, g2 = np.pad(o, ((0, W - len(o)), (0, 0)), mode="edge"), np.pad(g, ((0, W - len(g)), (0, 0)), mode="edge")
        else:
            s = random.randrange(0, len(o) - W + 1) if random.random() > 0.2 else 0; o2, g2 = o[s:s + W], g[s:s + W]
        xs.append(o2); ys.append(g2); ms.append(np.r_[np.full(BURN, s == 0), np.ones(W - BURN, bool)])
    return torch.tensor(np.stack(xs)), torch.tensor(np.stack(ys)), torch.tensor(np.stack(ms))
def evaluate():
    m.eval(); a_m, a_p = [], []
    with torch.no_grad():
        for _, o, g in val:
            p, _ = m(torch.tensor(o)[None]); gt = torch.tensor(g)
            mo = torch.tensor(o[:, 6:9]); mo = mo / mo.norm(dim=-1, keepdim=True)
            a_p.append(ang(p[0], gt)); a_m.append(ang(mo, gt))
    m.train(); a_p, a_m = torch.cat(a_p), torch.cat(a_m)
    return float(a_m.mean()), float(a_m.max()), float(a_p.mean()), float(torch.quantile(a_p, 0.99)), float(a_p.max())
print("val Mahony mean %.2f max %.2f | est mean %.2f p99 %.2f max %.2f (untrained)" % evaluate(), flush=True)
steps = int(__import__("os").environ.get("STEPS", "3000"))
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
for it in range(steps + 1):
    x, y, mk = batch(tr); p, _ = m(x)
    e = 1 - (p * y).sum(-1)
    loss = (e * mk).sum() / mk.sum()
    opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); sched.step()
    if it % 500 == 0 or it == steps: print(f"it {it} loss {loss.item():.5f} | val Mahony mean %.2f max %.2f | est mean %.2f p99 %.2f max %.2f" % evaluate(), flush=True)
torch.save({"state": m.state_dict(), "mu": mu, "sd": sd}, out)
print("saved", out)
# held-out: streams/policy.csv of the HOLD folder (here: the realistic suite's flat 8.5 dash under the IMU filter), never trained on
hold = sorted(glob.glob(f"{__import__('os').environ.get('HOLD', '/nonexistent')}/cases/*/streams/policy.csv"))
m.eval()
for f in hold:
    R = list(csv.DictReader(open(f)))
    o = np.array([[float(r[f"obs_{i}"]) for i in range(60)] for r in R], np.float32)
    g = torch.tensor(grav(np.array([[float(r[k]) for k in ("quat_w", "quat_x", "quat_y", "quat_z")] for r in R], np.float32)))
    with torch.no_grad(): p, _ = m(torch.tensor(o)[None])
    mo = torch.tensor(o[:, 6:9]); mo = mo / mo.norm(dim=-1, keepdim=True)
    a, b = ang(mo, g), ang(p[0], g)
    print(f"HOLD flat dash: Mahony mean {a.mean():.2f} max {a.max():.2f} | est mean {b.mean():.2f} p99 {torch.quantile(b, 0.99):.2f} max {b.max():.2f}")
