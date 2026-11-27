"""it23 omni lane: a share of resampled, non-sprint, non-standing envs get
vx = 0 with a pure lateral, pure yaw, or lateral+yaw command (the scorecard's
track_0_±0.5_0, track_0_1_0, track_0_0_±1 shapes). The base draws vy, wz
uniformly but ACS rewrites vx around the current speed and forward/sprint
lanes zero vy and wz, so vx ~ 0 with vy or wz != 0 is almost never seen.
Applied after ACS and the sprint lane, so it is not overwritten.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch

from iterations.it17_fastcap.commands import FlatSprintVelocityCommand, FlatSprintVelocityCommandCfg


class OmniLaneVelocityCommand(FlatSprintVelocityCommand):
    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.is_omni_env = torch.zeros(self.num_envs, dtype=torch.bool, device=self.device)

    def _resample_command(self, env_ids: torch.Tensor) -> None:
        super()._resample_command(env_ids)
        if env_ids.numel() == 0:
            return
        n = env_ids.numel()
        sel = torch.rand(n, device=self.device) < float(self.cfg.rel_omni_envs)
        sel &= ~self.is_sprint_env[env_ids] & ~self.is_standing_env[env_ids]
        ids = env_ids[sel]
        k = ids.numel()
        if k == 0:
            return
        kind = torch.randint(0, 3, (k,), device=self.device)  # 0 lateral, 1 yaw, 2 both
        lo, hi = self.cfg.omni_lat_range
        vy = torch.sign(torch.rand(k, device=self.device) - 0.5) * (lo + torch.rand(k, device=self.device) * (hi - lo))
        lo, hi = self.cfg.omni_yaw_range
        wz = torch.sign(torch.rand(k, device=self.device) - 0.5) * (lo + torch.rand(k, device=self.device) * (hi - lo))
        self.vel_command_b[ids, 0] = 0.0
        self.vel_command_b[ids, 1] = torch.where(kind != 1, vy, torch.zeros_like(vy))
        self.vel_command_b[ids, 2] = torch.where(kind != 0, wz, torch.zeros_like(wz))
        self.vel_command_w[ids] = self.vel_command_b[ids]
        for flag in ("is_heading_env", "is_world_env", "is_forward_env", "is_atcap_env",
                     "is_lowspeed_env", "is_probe_env"):
            getattr(self, flag)[ids] = False
        self.is_omni_env[env_ids] = sel


@dataclass(kw_only=True)
class OmniLaneVelocityCommandCfg(FlatSprintVelocityCommandCfg):
    rel_omni_envs: float = 0.25
    omni_lat_range: tuple[float, float] = (0.2, 1.0)   # m/s; the scorecard asks up to 1.0
    omni_yaw_range: tuple[float, float] = (0.3, 1.0)   # rad/s

    def build(self, env) -> OmniLaneVelocityCommand:
        return OmniLaneVelocityCommand(self, env)


def upgrade_twist_to_omni(env_cfg, rel_omni_envs: float) -> None:
    import dataclasses as dc

    old = env_cfg.commands["twist"]
    fields = {f.name: getattr(old, f.name) for f in dc.fields(old)}
    fields.update(rel_omni_envs=rel_omni_envs)
    env_cfg.commands["twist"] = OmniLaneVelocityCommandCfg(**fields)
