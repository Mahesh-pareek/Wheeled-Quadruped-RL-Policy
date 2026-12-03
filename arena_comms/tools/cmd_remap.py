"""cmd_remap.py <in policy dir> <out dir> "<c0>:<m0>,<c1>:<m1>,..."  (pc-a, 4 Dec)

Wrap a TorchScript net so the forward command it sees is remapped by a piecewise-linear table (command -> command the
net is fed), held flat outside the table. Everything else passes through. Purpose: a capped sprint arm that runs 1-1.5 m/s
above its command at 4.5-6 m/s (trained on 3.5-9.5 m/s commands with a progress reward) can be fed a lower command so the
achieved speed tracks the real one, without retraining. The table is the inverse of the arm's measured steady speed.

Input layout (as the tree feeds the actors): 360-d, term-grouped history of 6 frames; the command term is first, 6 frames
x (vx, vy, wz), so forward-command entries are indices 0, 3, 6, 9, 12, 15.
"""
import os, shutil, sys, torch

src, out, spec = sys.argv[1], sys.argv[2], sys.argv[3]
pts = sorted((float(a), float(b)) for a, b in (p.split(":") for p in spec.split(",")))
inner = torch.jit.load(f"{src}/policy.pt" if os.path.exists(f"{src}/policy.pt") else f"{src}/final.pt")


class CmdRemap(torch.nn.Module):
    def __init__(self, m, xs, ys):
        super().__init__()
        self.m = m
        self.register_buffer("xs", torch.tensor(xs, dtype=torch.float32))
        self.register_buffer("ys", torch.tensor(ys, dtype=torch.float32))
        self.register_buffer("idx", torch.tensor([0, 3, 6, 9, 12, 15], dtype=torch.long))

    @torch.jit.export
    def reset(self):
        self.m.reset()

    def remap(self, v: torch.Tensor) -> torch.Tensor:
        xs, ys = self.xs, self.ys
        v = torch.clamp(v, float(xs[0]), float(xs[-1]))
        k = torch.clamp(torch.searchsorted(xs, v, right=True) - 1, 0, xs.numel() - 2)
        x0, x1, y0, y1 = xs[k], xs[k + 1], ys[k], ys[k + 1]
        return y0 + (v - x0) * (y1 - y0) / torch.clamp(x1 - x0, min=1e-6)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        o = obs.clone()
        cols = o[:, self.idx]
        sign = torch.sign(cols)
        mag = torch.abs(cols)
        fwd = cols > 0.0           # remap forward commands only; reverse / zero pass through
        o[:, self.idx] = torch.where(fwd, sign * self.remap(mag), cols)
        return self.m(o)


xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
w = torch.jit.script(CmdRemap(inner, xs, ys))
os.makedirs(out, exist_ok=True)
w.save(f"{out}/policy.pt")
if os.path.exists(f"{src}/deploy.yaml"):
    shutil.copy(f"{src}/deploy.yaml", f"{out}/deploy.yaml")
x = torch.zeros(1, 360); x[0, [0, 3, 6, 9, 12, 15]] = 6.0
print(f"[cmd_remap] {src} -> {out}: table {pts}; cmd 6.0 -> {float(w.remap(torch.tensor([6.0]))[0]):.3f}")
