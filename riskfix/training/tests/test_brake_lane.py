"""Self-check of the riskfix brake lane: after the brake time the command falls at 3 m/s^2 and stops at its target."""
from types import SimpleNamespace

import torch

from iterations.stride_control import commands
from xterra_loco.mjlab.tasks.velocity.mdp.commands import XTerraVelocityCommand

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
print("brake lane ok")
