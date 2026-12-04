"""Make a warm-start checkpoint for it10 from an it9 checkpoint.

--actor_pad / --critic_pad append that many zero input columns to the first
layer (the heading features are the last terms of each group), so the padded
policy and value function are identical to the source at the start.
--leg_std / --wheel_std overwrite the action std (it9_e: legs 1.0-1.4,
wheels 2.3). The optimizer state is dropped; --warm_start starts a fresh one.
"""
import argparse

import torch

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("dst")
ap.add_argument("--actor_pad", type=int, default=0)
ap.add_argument("--critic_pad", type=int, default=0)
ap.add_argument("--leg_std", type=float)
ap.add_argument("--wheel_std", type=float)
ap.add_argument("--zero_wheel_out", action="store_true",
                help="zero the actor's wheel output rows (wheel action = 0)")
a = ap.parse_args()

ck = torch.load(a.src, map_location="cpu", weights_only=False)
for key, pad in (("actor_state_dict", a.actor_pad), ("critic_state_dict", a.critic_pad)):
    w = ck[key]["mlp.0.weight"]
    if pad:
        ck[key]["mlp.0.weight"] = torch.cat([w, torch.zeros(w.shape[0], pad, dtype=w.dtype)], dim=1)
    print(key, tuple(w.shape), "->", tuple(ck[key]["mlp.0.weight"].shape))
std = ck["actor_state_dict"]["distribution.std_param"]
wheel = torch.tensor([j % 4 == 3 for j in range(16)])
if a.leg_std is not None:
    std[~wheel] = a.leg_std
if a.wheel_std is not None:
    std[wheel] = a.wheel_std
print("std", [round(float(s), 3) for s in std])
if a.zero_wheel_out:
    sd = ck["actor_state_dict"]
    rows = [j for j in range(16) if j % 4 == 3]
    sd["mlp.6.weight"][rows] = 0.0
    sd["mlp.6.bias"][rows] = 0.0
    print("zeroed wheel output rows", rows)
ck.pop("optimizer_state_dict", None)
torch.save(ck, a.dst)
