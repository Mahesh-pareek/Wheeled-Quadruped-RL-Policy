import os
from dataclasses import dataclass

import torch

from xterra_loco.mjlab.tasks.velocity.mdp.commands import XTerraVelocityCommand, XTerraVelocityCommandCfg

# Sideways commands for the fast and recovery profiles (28 Nov, lineage retrain with sideways tracking). Those profiles
# set vy = 0 for every moving env; with STRIDE_VY_FRAC > 0 that share of the moving envs gets vy = +-U(STRIDE_VY_MIN,
# STRIDE_VY_MAX) m/s instead (as the gallop chain's XTY_ENVS). Off by default; the control profile has its own lateral lanes.
VY_FRAC = float(os.environ.get("STRIDE_VY_FRAC", "0"))
VY_MIN = float(os.environ.get("STRIDE_VY_MIN", "0.2"))
VY_MAX = float(os.environ.get("STRIDE_VY_MAX", "0.5"))
# 4 Dec (trot speed stage), control profile with STRIDE_ACS=1; all off unless set:
#   STRIDE_CMD_MIX=1  re-deal the 20 lanes: 7 ACS (35 %), 8 top-band (40 %), 2 sideways, 2 turn in place, 1 stand (was 5 / 3 /
#                     6 / 3 / 3), by mapping each env's lane onto an existing lane type (all downstream lane logic unchanged)
#   STRIDE_TOP_LO=v   lower end of the top-band draw (default 3.0; the band is [TOP_LO, cap])
#   STRIDE_ACS_LO=d   ACS offset is U(ACS_LO, acs_dv) around the current speed instead of U(-acs_dv, acs_dv) (e.g. 0: only ask
#                     for the same speed or faster)
CMD_MIX = os.environ.get("STRIDE_CMD_MIX", "0") == "1"
_MIX = [0, 1, 2, 3, 4, 0, 1, 5, 6, 19, 5, 6, 19, 5, 6, 7, 8, 13, 14, 16]
TOP_LO = float(os.environ.get("STRIDE_TOP_LO", "3.0"))
ACS_LO = os.environ.get("STRIDE_ACS_LO")
# 5 Dec (turning at speed): the top-band lanes are straight (wz = 0). STRIDE_TOP_WZ_FRAC=f gives that share of them a yaw-rate
# command of +-U(STRIDE_TOP_WZ, e.g. "0.3:0.8") rad/s, the protocol's weakest case (payloads at 4-7 m/s while turning).
TOP_WZ_FRAC = float(os.environ.get("STRIDE_TOP_WZ_FRAC", "0"))
TOP_WZ = tuple(float(x) for x in os.environ.get("STRIDE_TOP_WZ", "0.3:0.8").split(":"))


class StrideCommand(XTerraVelocityCommand):
    def _resample_command(self, env_ids):
        super()._resample_command(env_ids)
        lane = env_ids % 20
        if CMD_MIX:
            lane = torch.tensor(_MIX, device=env_ids.device)[lane]
        if self.cfg.profile == "control":
            lateral = env_ids[(lane >= 7) & (lane < 13)]
            turning = env_ids[(lane >= 13) & (lane < 16)]
            stand = env_ids[(lane >= 16) & (lane < 19)]
            bridge = env_ids[lane == 19]
            self.is_standing_env[env_ids] = (lane >= 16) & (lane < 19)
            self.is_heading_env[env_ids] = False
            self.is_forward_env[env_ids] = lane == 19
            self.is_probe_env[env_ids] = False
            self.is_atcap_env[env_ids] = False
            self.is_lowspeed_env[env_ids] = lane < 16
            self.vel_command_b[env_ids, 0] = torch.empty(len(env_ids), device=self.device).uniform_(-1.0, 3.0)
            self.vel_command_b[lateral, 0] = 0.0
            self.vel_command_b[lateral, 2] = 0.0
            self.vel_command_b[lateral, 1] = torch.where(
                torch.rand(len(lateral), device=self.device) < 0.5, -0.5, 0.5)
            self.vel_command_b[turning, :2] = 0.0
            self.vel_command_b[turning, 2] = torch.where(
                torch.rand(len(turning), device=self.device) < 0.5, -1.0, 1.0)
            self.vel_command_b[stand] = 0.0
            self.vel_command_b[bridge, 0] = torch.empty(len(bridge), device=self.device).uniform_(
                min(TOP_LO, self.cfg.ranges.lin_vel_x[1]), self.cfg.ranges.lin_vel_x[1])
            self.vel_command_b[bridge, 1:] = 0.0
            if self.cfg.acs:
                self._acs(env_ids, lane, lateral)
            hic = getattr(self._env, "_roll_hicmd", None)
            if hic is not None:   # slow-net hand-over starts (rolling_start.bank_start): ask for well above the start speed
                h = env_ids[hic[env_ids]]
                if len(h):
                    lo, hi = self._env._roll_hi_range
                    self.vel_command_b[h, 0] = torch.empty(len(h), device=self.device).uniform_(lo, min(hi, self.cfg.ranges.lin_vel_x[1]))
                    self.vel_command_b[h, 1:] = 0.0
                    self.is_standing_env[h] = False
                    self.is_forward_env[h] = True
                    hic[h] = False
            self.vel_command_w[env_ids] = self.vel_command_b[env_ids]
            return
        if self.cfg.profile in ("fast", "recovery"):
            sprint = env_ids[lane < self.cfg.fast_straight_lanes]
            turning = env_ids[(lane >= self.cfg.fast_straight_lanes) & (lane < 18)]
            transition = env_ids[lane == 18]
            stand = env_ids[lane == 19]
            moving = env_ids[lane < 19]
            self.is_standing_env[env_ids] = lane == 19
            self.is_heading_env[env_ids] = False
            self.is_forward_env[env_ids] = lane < self.cfg.fast_straight_lanes
            self.is_probe_env[env_ids] = False
            self.is_atcap_env[env_ids] = lane < self.cfg.fast_straight_lanes
            self.is_lowspeed_env[env_ids] = False
            self.vel_command_b[moving, 0] = torch.empty(len(moving), device=self.device).uniform_(
                1.0 if self.cfg.profile == "recovery" else max(5.5, self.cfg.ranges.lin_vel_x[1] - self.cfg.fast_speed_band),
                self.cfg.ranges.lin_vel_x[1])
            self.vel_command_b[moving, 1:] = 0.0
            self.vel_command_b[turning, 2] = torch.empty(len(turning), device=self.device).uniform_(-0.5, 0.5)
            if VY_FRAC > 0 and len(moving):
                side = moving[torch.rand(len(moving), device=self.device) < VY_FRAC]
                if len(side):
                    mag = torch.empty(len(side), device=self.device).uniform_(VY_MIN, VY_MAX)
                    self.vel_command_b[side, 1] = torch.where(torch.rand(len(side), device=self.device) < 0.5, -mag, mag)
            self.vel_command_b[transition, 0] = torch.empty(len(transition), device=self.device).uniform_(2.0, 5.5)
            self.time_left[sprint] = self._env.cfg.episode_length_s + 1.0
            self.vel_command_b[stand] = 0.0
            self.vel_command_w[env_ids] = self.vel_command_b[env_ids]
            return
        sprint = env_ids[lane < 10]
        low = env_ids[(lane >= 15) & (lane < 18)]
        stand = env_ids[lane >= 18]
        self.is_standing_env[env_ids] = lane >= 18
        self.is_heading_env[env_ids] = False
        self.is_forward_env[env_ids] = False
        self.is_probe_env[env_ids] = False
        self.is_atcap_env[env_ids] = lane < 10
        self.is_lowspeed_env[env_ids] = (lane >= 15) & (lane < 18)
        self.vel_command_b[sprint, 0] = torch.empty(len(sprint), device=self.device).uniform_(
            self.cfg.ranges.lin_vel_x[1] - self.cfg.sprint_band, self.cfg.ranges.lin_vel_x[1])
        self.vel_command_b[sprint, 1:] = 0.0
        self.is_forward_env[sprint] = True
        self.time_left[sprint] = self._env.cfg.episode_length_s + 1.0
        self.vel_command_b[low, 0] = torch.empty(len(low), device=self.device).uniform_(-0.5, 1.5)
        self.vel_command_b[low, 1] *= 0.5
        lateral = env_ids[lane == 16]
        turning = env_ids[lane == 17]
        self.vel_command_b[lateral, 0] = 0.0
        self.vel_command_b[lateral, 2] = 0.0
        self.vel_command_b[lateral, 1] = torch.where(
            torch.rand(len(lateral), device=self.device) < 0.5, -0.5, 0.5)
        self.vel_command_b[turning, :2] = 0.0
        self.vel_command_b[turning, 2] = torch.where(
            torch.rand(len(turning), device=self.device) < 0.5, -1.0, 1.0)
        self.vel_command_b[stand] = 0.0
        self.vel_command_w[env_ids] = self.vel_command_b[env_ids]


    def _acs(self, env_ids, lane, lateral):
        """STRIDE_ACS=1 (24 Nov): adaptive command scheduling (as the gallop chain's acs_command.py, paper Eq. 8).
        Lanes 0-4 draw vx from the whole [-1, cap] range (not [-1, 3]); a share acs_frac of them draw it within +-acs_dv
        of the robot's current forward speed (centre clamped >= 0, result clamped to the range), so speed changes are
        gradual. Lanes 5, 6 and 19 always draw 3..cap so the top band is trained before ACS can climb there. Lateral lanes keep vy +-0.5 and, half the time,
        get an ACS forward speed too (sideways tracking while driving)."""
        lo, hi = -1.0, float(self.cfg.ranges.lin_vel_x[1])
        acs = env_ids[lane < 5]                         # 25 %: ACS lanes
        top = env_ids[(lane == 5) | (lane == 6) | (lane == 19)]   # 15 %: always 3..cap
        if len(acs):
            self.vel_command_b[acs, 0] = torch.empty(len(acs), device=self.device).uniform_(lo, hi)
        if len(top):
            self.vel_command_b[top, 0] = torch.empty(len(top), device=self.device).uniform_(min(TOP_LO, hi), hi)
            self.vel_command_b[top, 1:] = 0.0
            if TOP_WZ_FRAC > 0:
                tw = top[torch.rand(len(top), device=self.device) < TOP_WZ_FRAC]
                if len(tw):
                    mag = torch.empty(len(tw), device=self.device).uniform_(*TOP_WZ)
                    self.vel_command_b[tw, 2] = torch.where(torch.rand(len(tw), device=self.device) < 0.5, -mag, mag)
        moving = torch.cat([acs[torch.rand(len(acs), device=self.device) < self.cfg.acs_frac],
                            lateral[torch.rand(len(lateral), device=self.device) < 0.5]])
        if len(moving):
            v = torch.nan_to_num(self.robot.data.root_link_lin_vel_b[moving, 0], nan=0.0, posinf=0.0, neginf=0.0).clamp(min=0.0)   # centre >= 0: no chasing a backward slide
            if ACS_LO is not None:
                a = float(ACS_LO)
                off = a + torch.rand_like(v) * (self.cfg.acs_dv - a)
            else:
                off = (torch.rand_like(v) * 2.0 - 1.0) * self.cfg.acs_dv
            self.vel_command_b[moving, 0] = (v + off).clamp(lo, hi)


@dataclass(kw_only=True)
class StrideCommandCfg(XTerraVelocityCommandCfg):
    acs: bool = False
    acs_frac: float = 0.75
    acs_dv: float = 1.0
    sprint_band: float = 1.0
    profile: str = "mixed"
    fast_straight_lanes: int = 12
    fast_speed_band: float = 2.0

    def build(self, env):
        return StrideCommand(self, env)
