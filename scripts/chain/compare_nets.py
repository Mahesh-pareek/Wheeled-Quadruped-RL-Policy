"""Compare two exported nets: tensor names and shapes, then actions over a stateful random rollout.
    python scripts/chain/compare_nets.py <a.pt> <b.pt> [steps=1200]"""
import sys
import torch

a, b = torch.jit.load(sys.argv[1]), torch.jit.load(sys.argv[2])
steps = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
sa, sb = a.state_dict(), b.state_dict()
assert set(sa) == set(sb), f"tensor names differ: {sorted(set(sa) ^ set(sb))}"
bad = [k for k in sa if sa[k].shape != sb[k].shape]
assert not bad, f"tensor shapes differ: {bad}"
n = sum(v.numel() for v in sa.values())
wdiff = max((sa[k].float() - sb[k].float()).abs().max().item() for k in sa if sa[k].numel())
dim = int(sys.argv[4]) if len(sys.argv) > 4 else 360
for m in (a, b):
    if hasattr(m, "reset"):
        m.reset()
g = torch.Generator().manual_seed(0)
mx = 0.0
with torch.no_grad():
    for _ in range(steps):
        x = torch.randn(1, dim, generator=g) * 0.5
        mx = max(mx, (a(x) - b(x)).abs().max().item())
print(f"[compare] same {len(sa)} tensors and shapes ({n:,} values, input {dim}); max weight diff {wdiff:.3g}; "
      f"max action diff over {steps} stateful steps {mx:.3g}")
