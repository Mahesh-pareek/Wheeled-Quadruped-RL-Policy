"""make_warm.py <parent checkpoint> <out> <std> <lr>: the parent checkpoint with every action std clamped to <std> and the
optimizer's learning rate set to <lr>, as the warm start of the low-action-std stages (gallop stage 18, slow stages 12-13)."""
import sys

import torch

src, out, std, lr = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
d = torch.load(src, map_location="cpu", weights_only=False)
d["actor_state_dict"]["distribution.std_param"].clamp_(max=std)
for g in d["optimizer_state_dict"]["param_groups"]:
    g["lr"] = lr
torch.save(d, out)
print(out, "std max", d["actor_state_dict"]["distribution.std_param"].max().item(), "lr", lr)
