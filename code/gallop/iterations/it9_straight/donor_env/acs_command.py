"""Adaptive Command Scheduling (ACS) velocity command  --  paper Eq. 8.

Paper: "Extending the Speed Limit of Quadrupedal Locomotion via Refined Actuator
Modeling and Adaptive Command Scheduling" (arXiv 2609.13289).

    v_cmd[t+1]  ~  Uniform( v_curr[t] - dv ,  v_curr[t] + dv ),   dv = 1 m/s

i.e. the next forward-speed command is drawn from a window centred on the speed
the robot is ACTUALLY doing, instead of from the whole [-cap, +cap] range.  The
acceleration being asked for then adapts to the robot's state (gentle at
start-up, larger mid-speed, smaller near top speed) rather than being a fixed
number the actuators may not be able to deliver.

This file only ADDS a subclass; nothing in the shared xterra_loco code is edited.
"""

from __future__ import annotations                      # allow `X | None` style hints on older Pythons

from dataclasses import dataclass                       # the cfg classes below are dataclasses (mjlab style)
from typing import TYPE_CHECKING                        # import ManagerBasedRlEnv for type hints only

import torch                                            # all command tensors live on the GPU as torch tensors

# The shared command term we extend.  It already owns the "at-cap", "low-speed"
# and "probe" sampling lanes and the per-step tracking metrics the speed
# curriculum reads, so we inherit all of that and only change the sampling.
from xterra_loco.mjlab.tasks.velocity.mdp.commands import (
    XTerraVelocityCommand,                              # the runtime command term (does the sampling)
    XTerraVelocityCommandCfg,                           # its config dataclass (holds the settings)
)

if TYPE_CHECKING:                                       # never executed at runtime -> no import cost / cycles
    from mjlab.envs import ManagerBasedRlEnv


class AcsVelocityCommand(XTerraVelocityCommand):
    """XTerraVelocityCommand whose forward command follows Eq. 8 for a share of envs."""

    def _resample_command(self, env_ids: torch.Tensor) -> None:
        # Let the parent do its normal job first: draw a command, decide which
        # envs are "standing", and assign the at-cap / low-speed / probe lanes.
        super()._resample_command(env_ids)
        if env_ids.numel() == 0:                        # nothing was resampled this tick -> nothing to do
            return
        if not self.cfg.acs_enabled:                    # switch: lets you A/B test ACS against stock sampling
            return

        # ---- which of the resampled envs get ACS ---------------------------
        n = env_ids.numel()                             # number of envs being resampled right now
        # Random share `acs_frac` of envs (e.g. 0.75).  The rest keep the parent's
        # command so the at-cap lane keeps supplying samples at the top of the
        # envelope; the speed curriculum needs those samples to decide promotion.
        use_acs = torch.rand(n, device=self.device) < float(self.cfg.acs_frac)
        use_acs &= ~self.is_standing_env[env_ids]       # standing envs must stay at zero command
        use_acs &= ~self.is_atcap_env[env_ids]          # at-cap lane envs keep their pinned command
        ids = env_ids[use_acs]                          # the env indices ACS will rewrite
        if ids.numel() == 0:                            # nobody selected -> done
            return

        # ---- Eq. 8: window around the CURRENT forward speed ----------------
        # root_link_lin_vel_b is the base's linear velocity in the BODY frame, so
        # column 0 is "forward speed" exactly as the command's x axis defines it.
        v_curr = self.robot.data.root_link_lin_vel_b[ids, 0]
        dv = float(self.cfg.acs_dv)                     # half-width of the window, 1.0 m/s in the paper
        # uniform(-1, 1) * dv  ->  uniform(-dv, +dv); adding v_curr centres it.
        v_next = v_curr + (torch.rand_like(v_curr) * 2.0 - 1.0) * dv

        # The paper gives no clamp, but the sampled command must stay inside the
        # envelope the curriculum currently allows; otherwise the robot is asked
        # for speeds the tracking kernel and the speed gate do not expect.
        lo, hi = self.cfg.ranges.lin_vel_x              # (reverse limit, current forward cap) set by the curriculum
        v_next = v_next.clamp(float(lo), float(hi))

        # ---- write the new command ----------------------------------------
        self.vel_command_b[ids, 0] = v_next             # command in the body frame (what rewards/obs read)
        # The world-frame copy must be kept consistent; the parent does the same
        # after rewriting vel_command_b in its own lanes.
        self.vel_command_w[ids] = self.vel_command_b[ids]


@dataclass(kw_only=True)                                # kw_only matches the parent cfg, which has defaulted fields
class AcsVelocityCommandCfg(XTerraVelocityCommandCfg):
    """Parent cfg plus the three ACS knobs."""

    acs_enabled: bool = True                            # master switch
    acs_dv: float = 1.0                                 # Delta-v in Eq. 8 [m/s]
    acs_frac: float = 0.75                              # share of non-standing, non-at-cap envs that use ACS

    def build(self, env: "ManagerBasedRlEnv") -> AcsVelocityCommand:
        # mjlab calls build() to turn the cfg into the runtime term; returning
        # our subclass here is what makes the whole env use ACS.
        return AcsVelocityCommand(self, env)


def upgrade_twist_to_acs(env_cfg) -> None:
    """Swap the env's `twist` command cfg for the ACS one, keeping every field.

    Mirrors the shared `upgrade_twist_command_cfg`, which only knows the parent
    class.  Idempotent: calling it twice is harmless.
    """
    import dataclasses as _dc                           # local import, only needed here

    old = env_cfg.commands["twist"]                     # the cfg currently in the env
    if isinstance(old, AcsVelocityCommandCfg):          # already upgraded -> nothing to do
        return
    # Copy every dataclass field of the old cfg into the new class so nothing the
    # base recipe configured (ranges, lanes, heading control, ...) is lost.
    env_cfg.commands["twist"] = AcsVelocityCommandCfg(
        **{f.name: getattr(old, f.name) for f in _dc.fields(old)}
    )
