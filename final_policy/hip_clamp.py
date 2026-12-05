"""hip_clamp.py <in policy dir> <out dir> <deg>: wrap a TorchScript policy so the four hip side-joint actions are clamped to a
target of +-<deg> around the default (hip default 0, action scale read from deploy.yaml). Everything else passes through."""
import math, shutil, sys, os, torch, yaml
src, out, deg = sys.argv[1], sys.argv[2], float(sys.argv[3])
cfg = yaml.safe_load(open(f"{src}/deploy.yaml"))
order = cfg["action_joint_order"]
scale = {}
for a in cfg["actions"].values():
    for j, s in zip(a["joint_names"], a["scale"]):
        scale[j] = float(s)
idx = [order.index(f"{l}_hip_joint") for l in ("FL", "FR", "RL", "RR")]
lim = math.radians(deg) / scale["FL_hip_joint"]
inner = torch.jit.load(f"{src}/policy.pt" if os.path.exists(f"{src}/policy.pt") else f"{src}/final.pt")


class HipClamp(torch.nn.Module):
    def __init__(self, m, idx, lim):
        super().__init__()
        self.m = m
        self.register_buffer("lo", torch.full((len(order),), -1e9))
        self.register_buffer("hi", torch.full((len(order),), 1e9))
        for i in idx:
            self.lo[i] = -lim; self.hi[i] = lim

    @torch.jit.export
    def reset(self):
        self.m.reset()   # the router calls reset() on its inputs (heading integrators)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a = self.m(obs)
        return torch.maximum(torch.minimum(a, self.hi), self.lo)


w = torch.jit.script(HipClamp(inner, idx, lim))
os.makedirs(out, exist_ok=True)
for f in os.listdir(src):
    if f != "policy.pt" and os.path.isfile(f"{src}/{f}"):
        shutil.copy(f"{src}/{f}", out)
w.save(f"{out}/policy.pt")
print(f"[hip_clamp] {src} -> {out}: hip actions {idx} clamped to +-{lim:.3f} (= +-{deg} deg target)")
