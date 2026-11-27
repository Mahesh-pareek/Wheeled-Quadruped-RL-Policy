"""Adaptive Command Scheduling (paper Eq. 8): v_cmd ~ U(v_curr - dv, v_curr + dv)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch

from xterra_loco.mjlab.tasks.velocity.mdp.commands import (
    XTerraVelocityCommand,
    XTerraVelocityCommandCfg,
)

if TYPE_CHECKING:
    from mjlab.envs import ManagerBasedRlEnv


class AcsVelocityCommand(XTerraVelocityCommand):
    def _resample_command(self, env_ids: torch.Tensor) -> None:
        super()._resample_command(env_ids)
        if env_ids.numel() == 0 or not self.cfg.acs_enabled:
            return

        # Not standing envs (must stay at 0) or at-cap envs (they feed the speed cap).
        use_acs = torch.rand(env_ids.numel(), device=self.device) < float(self.cfg.acs_frac)
        use_acs &= ~self.is_standing_env[env_ids]
        use_acs &= ~self.is_atcap_env[env_ids]
        ids = env_ids[use_acs]
        if ids.numel() == 0:
            return

        v_curr = self.robot.data.root_link_lin_vel_b[ids, 0]
        dv = float(self.cfg.acs_dv)
        v_next = v_curr + (torch.rand_like(v_curr) * 2.0 - 1.0) * dv
        lo, hi = self.cfg.ranges.lin_vel_x              # set by the speed cap
        v_next = v_next.clamp(float(lo), float(hi))

        self.vel_command_b[ids, 0] = v_next
        self.vel_command_w[ids] = self.vel_command_b[ids]


@dataclass(kw_only=True)
class AcsVelocityCommandCfg(XTerraVelocityCommandCfg):
    acs_enabled: bool = True
    acs_dv: float = 1.0          # window half-width [m/s]
    acs_frac: float = 0.75       # share of eligible envs that use ACS

    def build(self, env: "ManagerBasedRlEnv") -> AcsVelocityCommand:
        return AcsVelocityCommand(self, env)


def upgrade_twist_to_acs(env_cfg) -> None:
    """Swap the `twist` command cfg for the ACS one, keeping every field."""
    import dataclasses as _dc

    old = env_cfg.commands["twist"]
    if isinstance(old, AcsVelocityCommandCfg):
        return
    env_cfg.commands["twist"] = AcsVelocityCommandCfg(
        **{f.name: getattr(old, f.name) for f in _dc.fields(old)}
    )
