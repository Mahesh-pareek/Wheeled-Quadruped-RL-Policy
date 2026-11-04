"""Per-cell speed curriculum for the sprint tasks.

Replaces ``speed_from_terrain_level`` and ``terrain_levels_vel``. Each cell, one
terrain family at one level, earns its own forward speed cap. The stock pair ties
one fleet-wide cap to the mean terrain level, which stalls, and lets a crash after
12 m count as a promotion. Here a fall can never promote.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:
    from mjlab.envs import ManagerBasedRlEnv


def _gate(level: torch.Tensor, num_rows: int) -> torch.Tensor:
    """The cap in m/s a cell needs before its robots may move up a level."""
    return 1.0 + 2.0 * level.float() / max(num_rows - 1, 1)


def sprint_curriculum(
    env: "ManagerBasedRlEnv",
    env_ids: torch.Tensor,
    command_name: str = "twist",
    cap_floor: float = 0.5,
    v_ceiling: float = 3.44,
    init_cap_flat: float = 0.5,
    init_cap_rough: float = 0.5,
    cap_step: float = 0.25,
    horizon: float = 75.0,
    success_ratio: float = 0.8,
    demote_ratio: float = 0.5,
    qualify_frac: float = 0.7,
    raise_at: float = 0.8,
    lower_at: float = 0.4,
    keep_hard_frac: float = 0.15,
) -> dict[str, torch.Tensor]:
    terrain = env.scene.terrain
    command = env.command_manager.get_term(command_name)
    num_rows, num_cols = terrain.terrain_origins.shape[:2]

    if getattr(env, "_xt_speed_table_cap", None) is None:
        cap = torch.full((num_cols, num_rows), float(init_cap_rough), device=env.device)
        cap[0] = float(init_cap_flat)  # Column 0 is flat by construction.
        env._xt_speed_table_cap = cap
        env._xt_speed_table_score = torch.full((num_cols, num_rows), 0.5, device=env.device)
    table_cap = env._xt_speed_table_cap
    table_score = env._xt_speed_table_score

    def stats() -> dict[str, torch.Tensor]:
        levels = terrain.terrain_levels.float()
        return {
            "cap_max": table_cap.max(),
            "cap_mean": table_cap.mean(),
            "cap_flat_top": table_cap[0, -1],
            "level_mean": levels.mean(),
            "level_max": levels.max(),
        }

    # Levels are frozen on an initial or restored reset, when the robots have not
    # driven and the ledger is empty (the guard _restore_terrain relies on).
    if env.common_step_counter == 0 or env_ids is None or env_ids.numel() == 0:
        command.cfg.ranges.lin_vel_x = (-0.5, float(table_cap.max()))
        return stats()

    types = terrain.terrain_types[env_ids]
    levels = terrain.terrain_levels[env_ids]
    steps = command.ep_moving_steps[env_ids]
    mean_cmd = command.ep_cmd[env_ids] / steps.clamp(min=1.0)
    ratio = command.ep_along[env_ids] / command.ep_cmd[env_ids].clamp(min=1e-6)
    moved = steps > 0
    timed_out = env.termination_manager.time_outs[env_ids]
    fell = env.termination_manager.terminated[env_ids]
    clean = ~command.ep_self_contact[env_ids]

    cell_cap = table_cap[types, levels]
    qualified = moved & (mean_cmd >= qualify_frac * cell_cap) & (mean_cmd >= 0.3)
    success = moved & timed_out & (ratio >= success_ratio) & clean

    # EMA per cell, with the step size scaled by how many episodes finished at once.
    cell_index = types * num_rows + levels
    size = num_cols * num_rows
    count = torch.zeros(size, device=env.device)
    total = torch.zeros(size, device=env.device)
    q_index = cell_index[qualified]
    count.scatter_add_(0, q_index, torch.ones_like(q_index, dtype=torch.float))
    total.scatter_add_(0, q_index, success[qualified].float())
    seen = count > 0
    if seen.any():
        alpha = 1.0 - (1.0 - 1.0 / horizon) ** count[seen]
        scores = table_score.view(-1)
        scores[seen] += alpha * (total[seen] / count[seen] - scores[seen])
        caps = table_cap.view(-1)
        up = seen & (scores >= raise_at)
        down = seen & (scores <= lower_at)
        caps[up] = (caps[up] + cap_step).clamp(max=v_ceiling)
        caps[down] = (caps[down] - cap_step).clamp(min=cap_floor)
        scores[up | down] = 0.5

    cell_cap = table_cap[types, levels]
    move_up = success & (cell_cap >= _gate(levels, num_rows))
    move_down = (fell | (moved & (ratio < demote_ratio))) & ~move_up
    terrain.update_env_origins(env_ids, move_up, move_down)

    # Keep part of the fleet on the hardest cells it has opened, to prevent forgetting.
    if keep_hard_frac > 0.0:
        keep = torch.rand(env_ids.numel(), device=env.device) < keep_hard_frac
        if keep.any():
            rows = torch.arange(num_rows, device=env.device)
            opened = table_cap >= _gate(rows, num_rows).unsqueeze(0)
            # A family's hardest open row is one above its last opened row.
            hardest = (opened.float() * (rows + 1).float()).amax(dim=1).long().clamp(max=num_rows - 1)
            ids = env_ids[keep]
            terrain.terrain_levels[ids] = hardest[terrain.terrain_types[ids]]
            terrain.env_origins[ids] = terrain.terrain_origins[
                terrain.terrain_levels[ids], terrain.terrain_types[ids]
            ]

    command.cfg.ranges.lin_vel_x = (-0.5, float(table_cap.max()))
    return stats()
