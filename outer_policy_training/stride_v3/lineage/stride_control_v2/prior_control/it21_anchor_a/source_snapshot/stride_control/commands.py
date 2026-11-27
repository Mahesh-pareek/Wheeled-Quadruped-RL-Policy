from dataclasses import dataclass

import torch

from xterra_loco.mjlab.tasks.velocity.mdp.commands import XTerraVelocityCommand, XTerraVelocityCommandCfg


class StrideCommand(XTerraVelocityCommand):
    def _resample_command(self, env_ids):
        super()._resample_command(env_ids)
        lane = env_ids % 20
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

    def build(self, env):
        return StrideCommand(self, env)
