"""Turn PR #17's baseline (nominal) actor into a stride_control warm-start checkpoint.
usage: extract_baseline.py <policy.pt with PR #17 composition> <donor model_N.pt (critic, std)> <out.pt>
The baseline's raw MLP baseline.nominal.core.core.{0,2,4,6} has the same 372-in / 16-out layout as the sprint actor
(swap_sprint.py); the donor's critic and std are kept, its optimizer state, teacher and dynamics head are dropped (warm start)."""
import sys

import torch

src, donor, out = sys.argv[1:4]
m = torch.jit.load(src)
core = dict(m.inner.m.fast.m.baseline.nominal.core.core.named_parameters())
ck = torch.load(donor, map_location="cpu", weights_only=False)
sd = ck["actor_state_dict"]
for i in (0, 2, 4, 6):
    for t in ("weight", "bias"):
        assert sd[f"mlp.{i}.{t}"].shape == core[f"{i}.{t}"].shape
        sd[f"mlp.{i}.{t}"] = core[f"{i}.{t}"].detach().clone()
for k in ("optimizer_state_dict", "stride_teacher", "dyn_head"):  # warm start loads before the dynamics head exists
    ck.pop(k, None)
ck["iter"] = 0
torch.save(ck, out)
print("ok", out, sorted(ck))
