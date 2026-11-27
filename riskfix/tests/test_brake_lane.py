"""Self-check of the riskfix brake lane: after the brake time the command falls at 3 m/s^2 and stops at its target."""
import importlib.util
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import torch

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R))   # this repo's xterra_loco
from xterra_loco.mjlab.tasks.velocity.mdp.commands import XTerraVelocityCommand

# by file: the root iterations/ package hides PR #17's stride_v3_training/iterations
spec = importlib.util.spec_from_file_location("commands", R / "stride_v3_training/iterations/stride_control/commands.py")
commands = importlib.util.module_from_spec(spec)
spec.loader.exec_module(commands)

XTerraVelocityCommand._update_command = lambda self: None   # parent's heading/standing logic is not under test
c = object.__new__(commands.StrideCommand)
c._env = SimpleNamespace(step_dt=0.02)
c.vel_command_b = torch.tensor([[8.0, 0, 0], [8.0, 0, 0]])
c.vel_command_w = c.vel_command_b.clone()
c.is_atcap_env = torch.tensor([True, True])
c.brake_clock = torch.tensor([0.1, float("inf")])
c.brake_to = torch.tensor([5.0, 0.0])
for _ in range(5):
    c._update_command()
assert float(c.vel_command_b[0, 0]) >= 7.94   # at most one braked step (float clock)
for _ in range(45):   # 0.9 s of braking: 8 - 2.7 = 5.3
    c._update_command()
assert abs(float(c.vel_command_b[0, 0]) - 5.3) < 0.07, c.vel_command_b
for _ in range(50):
    c._update_command()
assert float(c.vel_command_b[0, 0]) == 5.0 and float(c.vel_command_b[1, 0]) == 8.0
assert float(c.vel_command_w[0, 0]) == 5.0

for k in ("STRIDE_CARVE_FRAC", "STRIDE_BRAKE_FRAC"):   # off by default: no risk lanes and no extra random draws
    os.environ.pop(k, None)
rng = torch.get_rng_state()
off = object.__new__(commands.StrideCommand)
off._risk_lanes(torch.arange(2))
assert not hasattr(off, "brake_clock") and torch.equal(torch.get_rng_state(), rng)
print("brake lane ok")
