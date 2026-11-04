"""Speed-seeking velocity command for the sprint tasks.

Commands are drawn from fixed lanes, against a speed cap that the curriculum keeps
per terrain family and level. A coupled envelope stops reward being spent on
commands the wheels cannot physically deliver.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch
from mjlab.tasks.velocity.mdp.velocity_command import UniformVelocityCommand

from .commands import XTerraVelocityCommand, XTerraVelocityCommandCfg
from .sprint_rewards import self_contact_found

if TYPE_CHECKING:
    from mjlab.envs.manager_based_rl_env import ManagerBasedRlEnv

_WHEEL_RADIUS = 0.086
_WHEEL_STALL_SPEED = 40.0
_NOMINAL_MASS = 22.914
_NOMINAL_TRUNK_MASS = 8.07906075
_WHEEL_DAMPING = 0.345
_GRAVITY = 9.81


class SprintVelocityCommand(XTerraVelocityCommand):
    cfg: "SprintVelocityCommandCfg"

    def __init__(self, cfg: "SprintVelocityCommandCfg", env: "ManagerBasedRlEnv"):
        super().__init__(cfg, env)
        zeros = lambda: torch.zeros(self.num_envs, device=self.device)  # noqa: E731
        # Per-episode ledger for the curriculum. Not in `metrics`, so it stays out
        # of the console block; cleared in reset(), after the curriculum has read it.
        self.ep_along = zeros()
        self.ep_cmd = zeros()
        self.ep_moving_steps = zeros()
        self.ep_self_contact = torch.zeros(self.num_envs, dtype=torch.bool, device=self.device)
        self._robot_base_id = self.robot.find_bodies(["base"])[0][0]

    def reset(self, env_ids=None):
        extras = super().reset(env_ids)
        ids = env_ids if env_ids is not None else slice(None)
        self.ep_along[ids] = 0.0
        self.ep_cmd[ids] = 0.0
        self.ep_moving_steps[ids] = 0.0
        self.ep_self_contact[ids] = False
        return extras

    def _cell_caps(self) -> torch.Tensor:
        """The forward cap of each env's current terrain cell."""
        table = getattr(self._env, "_xt_speed_table_cap", None)
        terrain = self._env.scene.terrain
        levels = getattr(terrain, "terrain_levels", None)
        if table is None or levels is None:
            return torch.full((self.num_envs,), float(self.cfg.ranges.lin_vel_x[1]), device=self.device)
        return table[terrain.terrain_types, levels]

    def _axis_caps(self) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        one = torch.ones(self.num_envs, device=self.device)
        return (
            self._cell_caps(),
            one * float(self.cfg.vy_max),
            one * float(self.cfg.wz_max),
        )

    def _reachable_speed(self, env_ids: torch.Tensor) -> torch.Tensor:
        """Flat-ground top speed given this env's rolling drag and mass (sampler only)."""
        crr = getattr(self._env, "_xt_crr", None)
        crr = crr[env_ids] if crr is not None else torch.zeros(env_ids.numel(), device=self.device)
        mass = torch.full_like(crr, _NOMINAL_MASS)
        body_mass = self._env.sim.model.body_mass
        if body_mass.dim() == 2 and body_mass.shape[0] == self.num_envs:
            trunk = body_mass[env_ids, self.robot.indexing.body_ids[self._robot_base_id]]
            mass = mass + (trunk - _NOMINAL_TRUNK_MASS)
        drag = crr * mass * _GRAVITY * _WHEEL_RADIUS / (4.0 * _WHEEL_DAMPING)
        return _WHEEL_RADIUS * (_WHEEL_STALL_SPEED - drag)

    def _resample_command(self, env_ids: torch.Tensor) -> None:
        UniformVelocityCommand._resample_command(self, env_ids)
        n = env_ids.numel()
        if n == 0:
            return
        cfg = self.cfg
        device = self.device
        speed_now = self.robot.data.root_link_lin_vel_b[env_ids, 0]
        cap = self._cell_caps()[env_ids]

        lane = torch.rand(n, device=device)
        edges = torch.cumsum(
            torch.tensor(
                [cfg.lane_standing, cfg.lane_launch, cfg.lane_adaptive, cfg.lane_band, cfg.lane_overcommand],
                device=device,
            ),
            dim=0,
        )
        standing = lane < edges[0]
        launch = (lane >= edges[0]) & (lane < edges[1])
        adaptive = (lane >= edges[1]) & (lane < edges[2])
        band = (lane >= edges[2]) & (lane < edges[3])
        over = (lane >= edges[3]) & (lane < edges[4])
        low = lane >= edges[4]

        # Yaw first: it decides how much forward speed the wheels can still deliver.
        vx_guess = cap.clone()
        vx_guess[low] = 0.5
        vx_guess[over] = float(cfg.v_ceiling)
        wz_limit = torch.minimum(
            torch.full_like(cap, float(cfg.wz_max)),
            cfg.a_lat / vx_guess.abs().clamp(min=0.1),
        )
        wz = (2.0 * torch.rand(n, device=device) - 1.0) * wz_limit
        wz = torch.where(low, wz, wz * cfg.speed_yaw_scale)
        reach = self._reachable_speed(env_ids) - 0.198 * wz.abs()
        cap_now = torch.minimum(cap, reach).clamp(min=0.3)

        vx = torch.zeros(n, device=device)
        vx[launch] = cap_now[launch]
        spread = speed_now + (2.0 * torch.rand(n, device=device) - 1.0)
        vx[adaptive] = torch.minimum(spread[adaptive].clamp(min=-0.5), cap_now[adaptive])
        vx[band] = cap_now[band] * (0.9 + 0.1 * torch.rand(n, device=device)[band])
        vx[over] = float(cfg.v_ceiling)
        low_top = torch.minimum(cap_now, torch.ones_like(cap_now))
        vx[low] = ((2.0 * torch.rand(n, device=device) - 1.0) * low_top)[low]

        vy_limit = float(cfg.vy_max) * (1.0 - vx.abs() / float(cfg.v_ceiling)).clamp(min=0.0) + 0.1
        vy = (2.0 * torch.rand(n, device=device) - 1.0) * vy_limit
        vy = torch.where(low, vy, vy * cfg.speed_yaw_scale)
        # Low speed draws its yaw and lateral commands from the full range.
        wz[low] = ((2.0 * torch.rand(n, device=device) - 1.0) * float(cfg.wz_max))[low]

        command = torch.stack((vx, vy, wz), dim=1)
        command[standing] = 0.0
        self.vel_command_b[env_ids] = command
        self.vel_command_w[env_ids] = command
        self.is_standing_env[env_ids] = standing
        self.is_lowspeed_env[env_ids] = low
        self.is_atcap_env[env_ids] = launch | band
        self.is_probe_env[env_ids] = over

    def _update_metrics(self) -> None:
        super()._update_metrics()
        cmd_xy = self.vel_command_b[:, :2]
        cmd_norm = torch.norm(cmd_xy, dim=1)
        moving = cmd_norm > 0.1
        direction = cmd_xy / cmd_norm.clamp(min=1e-6).unsqueeze(1)
        along = (self.robot.data.root_link_lin_vel_b[:, :2] * direction).sum(dim=1)
        self.ep_along += torch.where(moving, along, torch.zeros_like(along))
        self.ep_cmd += torch.where(moving, cmd_norm, torch.zeros_like(cmd_norm))
        self.ep_moving_steps += moving.float()
        if self.cfg.self_contact_sensor is not None:
            self.ep_self_contact |= self_contact_found(self._env, self.cfg.self_contact_sensor)


@dataclass(kw_only=True)
class SprintVelocityCommandCfg(XTerraVelocityCommandCfg):
    lane_standing: float = 0.10
    lane_launch: float = 0.20
    lane_adaptive: float = 0.40
    lane_band: float = 0.20
    lane_overcommand: float = 0.05
    """What remains after these is the low-speed lane, 0.05 by default."""
    v_ceiling: float = 3.44
    vy_max: float = 1.0
    wz_max: float = 1.0
    a_lat: float = 2.5
    """Lateral acceleration budget, which limits yaw rate at speed, in m/s^2."""
    speed_yaw_scale: float = 1.0
    """Shrinks yaw and lateral commands outside the low-speed lane."""
    self_contact_sensor: str | None = "self_contact"

    def build(self, env: "ManagerBasedRlEnv") -> SprintVelocityCommand:
        return SprintVelocityCommand(self, env)
