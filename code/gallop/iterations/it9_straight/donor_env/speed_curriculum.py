"""Tracking-based forward-speed ceiling for the legs-only stage.

The stock `speed_from_terrain_level` ties the speed cap to the mean TERRAIN
level.  On flat ground nothing is ever promoted, so the cap never moves (and the
stock curriculum is known to deadlock even on rough ground).

The paper's grid curriculum is cited from another paper and no formulas are
given, so this is a simple rule of my own in the same spirit:

    every `window_steps` of high-band samples:
        e = sum(|v_cmd - v|) / sum(|v_cmd|)       (pooled RELATIVE error)
        e < up_thresh    ->  cap += step           (robot tracks well: ask for more)
        e > down_thresh  ->  cap -= step           (robot struggles: back off)

"High band" is the command-term metric `band_x_*`, which the shared command term
already accumulates for steps where |cmd_x| is near the current cap.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:
    from mjlab.envs import ManagerBasedRlEnv

# Attribute names start with "_xt_speed" ON PURPOSE.  The shared runner saves and
# restores every env attribute with that prefix in checkpoints (runner.py,
# _CURRICULUM_PREFIXES), so a --resume keeps the cap instead of restarting at x_min.
_CAP = "_xt_speed_cap_x"            # current forward cap [m/s]          (persisted)
_ERR = "_xt_speed_acc_err"          # accumulated |error| over the window (persisted)
_MAG = "_xt_speed_acc_mag"          # accumulated |command| over the window (persisted)
_CNT = "_xt_speed_acc_cnt"          # number of band samples in the window (persisted)


def speed_from_tracking(
    env: "ManagerBasedRlEnv",
    env_ids: torch.Tensor,                # envs whose episode just ended (mjlab passes these)
    command_name: str,                    # name of the velocity command term ("twist")
    x_min: float = 1.0,                   # starting cap [m/s]
    x_max: float = 6.0,                   # ceiling the cap may reach [m/s]
    step: float = 0.25,                   # cap change per decision [m/s]
    up_thresh: float = 0.20,              # relative error below which the cap rises
    down_thresh: float = 0.45,            # relative error above which the cap falls
    window_steps: float = 20000.0,        # band samples to collect before each decision
    reverse_abs: float = 1.0,             # reverse command limit; the lower edge never ramps
) -> dict[str, torch.Tensor]:
    term = env.command_manager.get_term(command_name)   # the (ACS) velocity command term
    assert term is not None

    # First call (or first call of a fresh run): initialise the state on the env.
    if not hasattr(env, _CAP):
        setattr(env, _CAP, float(x_min))
        setattr(env, _ERR, 0.0)
        setattr(env, _MAG, 0.0)
        setattr(env, _CNT, 0.0)

    # Add this call's finished episodes to the running totals.  The command term
    # holds per-env, per-episode sums; the curriculum runs BEFORE they are zeroed
    # (the shared command code says so), hence indexing by env_ids is valid.
    # NOTE: if these read as all zero in the first logs, the zeroing order differs
    # in your mjlab version -- see the smoke test in README.
    if env_ids.numel() > 0:
        setattr(env, _ERR, getattr(env, _ERR) + float(term.metrics["band_x_err"][env_ids].sum()))
        setattr(env, _MAG, getattr(env, _MAG) + float(term.metrics["band_x_mag"][env_ids].sum()))
        setattr(env, _CNT, getattr(env, _CNT) + float(term.metrics["band_x_cnt"][env_ids].sum()))

    cap = float(getattr(env, _CAP))                     # current cap
    rel_err = float("nan")                              # only defined when a decision is made

    if getattr(env, _CNT) >= window_steps and getattr(env, _MAG) > 1e-6:
        rel_err = getattr(env, _ERR) / getattr(env, _MAG)        # pooled relative error
        if rel_err < up_thresh:                         # tracks well -> raise the cap
            cap = min(cap + step, x_max)
        elif rel_err > down_thresh:                     # struggling -> lower it (never below x_min)
            cap = max(cap - step, x_min)
        setattr(env, _CAP, cap)
        setattr(env, _ERR, 0.0)                         # start a fresh window
        setattr(env, _MAG, 0.0)
        setattr(env, _CNT, 0.0)

    # Apply the cap.  The command term and ACS read `cfg.ranges.lin_vel_x`.
    term.cfg.ranges.lin_vel_x = (-float(reverse_abs), cap)

    # Values logged to TensorBoard under Curriculum/speed_levels/...
    return {
        "speed_cap_x": torch.tensor(cap),
        "rel_err_last": torch.tensor(0.0 if rel_err != rel_err else rel_err),  # nan -> 0 for logging
    }
