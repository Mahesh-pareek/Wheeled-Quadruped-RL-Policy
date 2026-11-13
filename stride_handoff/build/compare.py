"""Max action difference between two stateful TorchScript policies on the same 4 x 300-tick input trajectories."""
import sys

import torch

a, b = torch.jit.load(sys.argv[1]), torch.jit.load(sys.argv[2])
torch.manual_seed(0)
worst = 0.0
for _ in range(4):
    a.reset(); b.reset()
    base = torch.randn(1, 360) * 0.5
    base[:, 36:54] = torch.tensor([0, 0, -1.0]).repeat(6)  # level gravity in every history slot
    for t in range(300):  # forward command sweeps 0 -> 9 m/s so every hand-off branch runs
        o = base + 0.05 * torch.randn(1, 360)
        o[:, 0:18:3] = (t / 30.0) % 9.0
        o[:, 357:360] = 0
        worst = max(worst, float((a(o) - b(o)).abs().max()))
print("max |action diff|", worst)
assert worst == 0.0, "rebuild differs from the reference"
