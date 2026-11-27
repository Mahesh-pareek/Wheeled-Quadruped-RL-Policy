"""Speed x terrain grid curriculum.

Every robot sits in a cell (speed level s, terrain level t). Speed level s caps
its forward command at EDGES[s]; forward ("sprint") lanes sample inside
[EDGES[s-1], EDGES[s]]. Terrain level t is the generator row (difficulty).

At each episode end:
  success  (survived to time-out and delivered >= PROMOTE of the requested
           forward distance)  -> promote one axis (random, the other if maxed)
  failure  (fell / terminated early, or delivered < DEMOTE) -> demote the
           axis that is further along (normalised), by one.

Environment variables:
  STRIDE_GRID_EDGES        "2,4,6,7.5,8.5,9.5"   speed band upper edges [m/s]
  STRIDE_GRID_START_SPEED  0                    initial speed level
  STRIDE_GRID_PROMOTE      0.8
  STRIDE_GRID_DEMOTE       0.5
"""
import os
from dataclasses import dataclass

import torch

from iterations.stride_control.commands import StrideCommand, StrideCommandCfg


def edges():
    return [float(x) for x in os.environ.get("STRIDE_GRID_EDGES", "2,4,6,7.5,8.5,9.5").split(",")]


class GridCommand(StrideCommand):
    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.edges = torch.tensor(edges(), device=self.device)
        start = int(os.environ.get("STRIDE_GRID_START_SPEED", "0"))
        self.speed_level = torch.full((self.num_envs,), min(start, len(self.edges) - 1),
                                      dtype=torch.long, device=self.device)
        self.delivered = torch.zeros(self.num_envs, device=self.device)
        self.requested = torch.zeros(self.num_envs, device=self.device)

    def _resample_command(self, env_ids):
        super()._resample_command(env_ids)
        s = self.speed_level[env_ids]
        hi = self.edges[s]
        lo = torch.where(s > 0, self.edges[(s - 1).clamp(min=0)], torch.full_like(hi, 0.5))
        forward = self.is_forward_env[env_ids] | self.is_atcap_env[env_ids]
        sample = lo + (hi - lo) * torch.rand_like(hi)
        vx = self.vel_command_b[env_ids, 0]
        vx = torch.where(forward, sample, torch.minimum(vx, hi))
        self.vel_command_b[env_ids, 0] = vx
        self.vel_command_w[env_ids] = self.vel_command_b[env_ids]

    def _update_metrics(self):
        super()._update_metrics()
        dt = self._env.step_dt
        cmd = self.vel_command_b[:, 0]
        vx = self.robot.data.root_link_lin_vel_b[:, 0]
        active = cmd > 0.5
        self.requested += torch.where(active, cmd, torch.zeros_like(cmd)) * dt
        self.delivered += torch.where(active, torch.minimum(vx, cmd), torch.zeros_like(cmd)) * dt

    def reset(self, env_ids=None):
        self.delivered[env_ids] = 0.0
        self.requested[env_ids] = 0.0
        return super().reset(env_ids)


@dataclass(kw_only=True)
class GridCommandCfg(StrideCommandCfg):
    def build(self, env):
        return GridCommand(self, env)


def grid_curriculum(env, env_ids, command_name="twist"):
    command = env.command_manager.get_term(command_name)
    if env.common_step_counter == 0 or env_ids is None or len(env_ids) == 0:
        return {"speed_level": command.speed_level.float().mean(), "speed_cap": command.edges[command.speed_level].mean()}
    promote_at = float(os.environ.get("STRIDE_GRID_PROMOTE", "0.8"))
    demote_at = float(os.environ.get("STRIDE_GRID_DEMOTE", "0.5"))
    ratio = command.delivered[env_ids] / command.requested[env_ids].clamp(min=1e-3)
    no_request = command.requested[env_ids] < 1.0          # standing / lateral episodes: survival only
    timed_out = env.termination_manager.time_outs[env_ids]
    success = timed_out & (no_request | (ratio >= promote_at))
    failure = ~timed_out | (~no_request & (ratio < demote_at))

    terrain = env.scene.terrain
    has_grid = terrain is not None and getattr(terrain, "terrain_origins", None) is not None
    s = command.speed_level[env_ids]
    smax = len(command.edges) - 1
    if has_grid:
        t = terrain.terrain_levels[env_ids]
        tmax = terrain.terrain_origins.shape[0] - 1
    else:
        t = torch.zeros_like(s)
        tmax = 0
    pick_speed = torch.rand(len(env_ids), device=env.device) < 0.5
    pick_speed = torch.where(s >= smax, torch.zeros_like(pick_speed), pick_speed)
    pick_speed = torch.where(t >= tmax, torch.ones_like(pick_speed), pick_speed)
    up_s = success & pick_speed & (s < smax)
    up_t = success & ~pick_speed & (t < tmax)
    further_speed = (s.float() / max(smax, 1)) >= (t.float() / max(tmax, 1))
    down_s = failure & further_speed & (s > 0)
    down_t = failure & ~further_speed & (t > 0)
    command.speed_level[env_ids] = s + up_s.long() - down_s.long()
    if has_grid:
        terrain.update_env_origins(env_ids, up_t, down_t)
        terrain_mean = terrain.terrain_levels.float().mean()
    else:
        terrain_mean = torch.zeros((), device=env.device)
    return {"speed_level": command.speed_level.float().mean(),
            "speed_cap": command.edges[command.speed_level].mean(),
            "terrain_level": terrain_mean}
