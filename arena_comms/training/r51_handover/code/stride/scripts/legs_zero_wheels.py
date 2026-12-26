# legs_zero_wheels.py <in.pt> <out.pt>: zero the actor's four wheel outputs (never trained while the wheels were locked), wheel std 0.3
import sys, torch
d = torch.load(sys.argv[1], map_location="cpu", weights_only=False)
a = d["actor_state_dict"]; w = [3, 7, 11, 15]
a["mlp.6.weight"][w] = 0.0; a["mlp.6.bias"][w] = 0.0
std = a["distribution.std_param"]; std.clamp_(max=0.5); std[w] = 0.3
torch.save(d, sys.argv[2]); print("[zero-wheels] wrote", sys.argv[2], "std", [round(float(x), 2) for x in std])
