"""it16's sprint lane, moved onto flat ground and above full stick.

The terrain curriculum gives every env a fixed column (terrain_types): 0 is
"flat", 1 "random_rough". it16 drew sprints on both, so a third of its
held full-stick standing starts ran over 10 cm noise the dash never has,
where the flying trot falls (base_contact) and the rolling gait does not.
Here only flat-column envs are drawn, with probability XT17_SPRINT_FLAT, and
the sprint command is uniform on [FAST_CMD, max(cap, FAST_CMD)], so every
sprint is in the full-stick regime of rewards.py.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
from acs_command import AcsVelocityCommand

from iterations.it16_sprint.commands import SprintVelocityCommand, SprintVelocityCommandCfg

from .rewards import FAST_CMD

import os
# XT17_SPRINT_HI (used only by the 2.5 ms experiments, not by the final policy): the sprint draw used max(curriculum cap, FAST_CMD) as its top. The tracking curriculum cap
# hovers 5.5-6.75 (it backs off when the high band tracks badly), so sprints were ~6 m/s and a raised ceiling
# (LEGS_X_CEIL / XT10_X_MAX) never reached the commands. XT17_SPRINT_HI sets the sprint top directly.
SPRINT_HI = float(os.environ["XT17_SPRINT_HI"]) if os.environ.get("XT17_SPRINT_HI") else None


class FlatSprintVelocityCommand(SprintVelocityCommand):
    def reset(self, env_ids):
        if isinstance(env_ids, torch.Tensor) and env_ids.numel():
            draw = torch.rand(env_ids.numel(), device=self.device) < float(self.cfg.rel_sprint_envs)
            terrain = getattr(self._env.scene, "terrain", None)
            types = getattr(terrain, "terrain_types", None)
            if types is not None:
                draw &= types[env_ids] == int(self.cfg.flat_column)
            self.is_sprint_env[env_ids] = draw
            cap = SPRINT_HI if SPRINT_HI is not None else max(float(self.cfg.ranges.lin_vel_x[1]), FAST_CMD)
            self.sprint_vx[env_ids] = FAST_CMD + torch.rand(env_ids.numel(), device=self.device) * (cap - FAST_CMD)
            if os.environ.get("XT17_DEBUG") and bool(self.is_sprint_env[env_ids].any()):
                v = self.sprint_vx[env_ids][self.is_sprint_env[env_ids]]
                print(f"[sprint] n={v.numel()} vx min {float(v.min()):.2f} max {float(v.max()):.2f} (top {cap:.2f})", flush=True)
        return AcsVelocityCommand.reset(self, env_ids)


@dataclass(kw_only=True)
class FlatSprintVelocityCommandCfg(SprintVelocityCommandCfg):
    flat_column: int = 0

    def build(self, env) -> FlatSprintVelocityCommand:
        return FlatSprintVelocityCommand(self, env)


def upgrade_twist_to_flat_sprint(env_cfg, rel_sprint_envs: float) -> None:
    import dataclasses as dc

    old = env_cfg.commands["twist"]
    fields = {f.name: getattr(old, f.name) for f in dc.fields(old)}
    fields.update(rel_sprint_envs=rel_sprint_envs)
    env_cfg.commands["twist"] = FlatSprintVelocityCommandCfg(**fields)
