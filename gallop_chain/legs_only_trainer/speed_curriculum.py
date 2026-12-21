"""Tracking-based forward-speed cap.

Every `window_steps` high-band samples: e = sum|v_cmd - v| / sum|v_cmd|;
e < up_thresh -> cap += step, e > down_thresh -> cap -= step.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:
    from mjlab.envs import ManagerBasedRlEnv

# "_xt_speed" prefix: the starter runner saves these in checkpoints, so a resume keeps the cap.
_CAP = "_xt_speed_cap_x"
_ERR = "_xt_speed_acc_err"
_MAG = "_xt_speed_acc_mag"
_CNT = "_xt_speed_acc_cnt"


def speed_from_tracking(
    env: "ManagerBasedRlEnv",
    env_ids: torch.Tensor,
    command_name: str,
    x_min: float = 1.0,
    x_max: float = 6.0,
    step: float = 0.25,
    up_thresh: float = 0.20,
    down_thresh: float = 0.45,
    window_steps: float = 20000.0,
    reverse_abs: float = 1.0,
) -> dict[str, torch.Tensor]:
    term = env.command_manager.get_term(command_name)
    assert term is not None

    if not hasattr(env, _CAP):
        setattr(env, _CAP, float(x_min))
        setattr(env, _ERR, 0.0)
        setattr(env, _MAG, 0.0)
        setattr(env, _CNT, 0.0)

    if env_ids.numel() > 0:
        setattr(env, _ERR, getattr(env, _ERR) + float(term.metrics["band_x_err"][env_ids].sum()))
        setattr(env, _MAG, getattr(env, _MAG) + float(term.metrics["band_x_mag"][env_ids].sum()))
        setattr(env, _CNT, getattr(env, _CNT) + float(term.metrics["band_x_cnt"][env_ids].sum()))

    cap = float(getattr(env, _CAP))
    rel_err = float("nan")
    if getattr(env, _CNT) >= window_steps and getattr(env, _MAG) > 1e-6:
        rel_err = getattr(env, _ERR) / getattr(env, _MAG)
        if rel_err < up_thresh:
            cap = min(cap + step, x_max)
        elif rel_err > down_thresh:
            cap = max(cap - step, x_min)
        setattr(env, _CAP, cap)
        setattr(env, _ERR, 0.0)
        setattr(env, _MAG, 0.0)
        setattr(env, _CNT, 0.0)

    term.cfg.ranges.lin_vel_x = (-float(reverse_abs), cap)

    return {
        "speed_cap_x": torch.tensor(cap),
        "rel_err_last": torch.tensor(0.0 if rel_err != rel_err else rel_err),
    }
