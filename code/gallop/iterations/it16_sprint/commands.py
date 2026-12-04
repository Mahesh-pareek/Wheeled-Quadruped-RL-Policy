"""Sprint lane: the deploy condition, trained.

The 100 m dash is a standing start with full forward stick held for ~18 s.
Training never shows it: commands resample every 2.5 s, 75% of them through
ACS (within +-1 m/s of the current speed, so ~1 m/s from rest), and episodes
are 14 s. it11_b600 takes ~5 s to reach 6 m/s; at its 6.2 m/s cruise a flying
100 m would take 16.1 s against 17.6 s from standing.

A share ``rel_sprint_envs`` of episodes is drawn as sprints at reset: forward
command uniform on [cap - sprint_band, cap] (cap = the speed curriculum's
current forward ceiling), zero lateral and yaw, held for the whole episode
through every resample. KAIST Hound (arXiv:2312.17507) starts 75% of its
episodes from a stop for the same reason.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
from acs_command import AcsVelocityCommand, AcsVelocityCommandCfg


class SprintVelocityCommand(AcsVelocityCommand):
    def __init__(self, cfg: "SprintVelocityCommandCfg", env):
        super().__init__(cfg, env)
        self.is_sprint_env = torch.zeros(self.num_envs, dtype=torch.bool, device=self.device)
        self.sprint_vx = torch.zeros(self.num_envs, device=self.device)

    def reset(self, env_ids):
        if isinstance(env_ids, torch.Tensor) and env_ids.numel():
            draw = torch.rand(env_ids.numel(), device=self.device) < float(self.cfg.rel_sprint_envs)
            self.is_sprint_env[env_ids] = draw
            cap = float(self.cfg.ranges.lin_vel_x[1])
            lo = max(cap - float(self.cfg.sprint_band), 0.5)
            self.sprint_vx[env_ids] = lo + torch.rand(env_ids.numel(), device=self.device) * (cap - lo)
        return super().reset(env_ids)

    def _resample_command(self, env_ids: torch.Tensor) -> None:
        super()._resample_command(env_ids)
        if env_ids.numel() == 0:
            return
        ids = env_ids[self.is_sprint_env[env_ids]]
        if ids.numel() == 0:
            return
        self.vel_command_b[ids, 0] = self.sprint_vx[ids]
        self.vel_command_b[ids, 1:] = 0.0
        self.vel_command_w[ids] = self.vel_command_b[ids]
        self.is_standing_env[ids] = False
        self.is_heading_env[ids] = False
        self.is_world_env[ids] = False
        self.is_forward_env[ids] = True
        self.is_atcap_env[ids] = False
        self.is_lowspeed_env[ids] = False
        self.is_probe_env[ids] = False


@dataclass(kw_only=True)
class SprintVelocityCommandCfg(AcsVelocityCommandCfg):
    rel_sprint_envs: float = 0.3
    sprint_band: float = 1.0   # [m/s] below the current forward cap

    def build(self, env) -> SprintVelocityCommand:
        return SprintVelocityCommand(self, env)


def upgrade_twist_to_sprint(env_cfg, rel_sprint_envs: float, sprint_band: float) -> None:
    import dataclasses as dc

    old = env_cfg.commands["twist"]
    fields = {f.name: getattr(old, f.name) for f in dc.fields(old)}
    fields.update(rel_sprint_envs=rel_sprint_envs, sprint_band=sprint_band)
    env_cfg.commands["twist"] = SprintVelocityCommandCfg(**fields)
