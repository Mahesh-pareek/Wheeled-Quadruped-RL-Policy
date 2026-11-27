from dataclasses import dataclass

import torch

from xterra_loco.mjlab.tasks.velocity.mdp.commands import XTerraVelocityCommand, XTerraVelocityCommandCfg


class StrideCommand(XTerraVelocityCommand):
    def _resample_command(self, env_ids):
        super()._resample_command(env_ids)
        lane = env_ids % 20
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
                3.0, self.cfg.ranges.lin_vel_x[1])
            self.vel_command_b[bridge, 1:] = 0.0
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


@dataclass(kw_only=True)
class StrideCommandCfg(XTerraVelocityCommandCfg):
    sprint_band: float = 1.0
    profile: str = "mixed"
    fast_straight_lanes: int = 12
    fast_speed_band: float = 2.0

    def build(self, env):
        return StrideCommand(self, env)
