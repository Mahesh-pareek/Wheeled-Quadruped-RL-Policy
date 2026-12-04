"""it17: it16's env (run with XT16_W_SPIN=0) plus

  XT17_FAST_CMD      full-stick threshold [m/s] (default 6.0 = deploy --vx)
  XT17_PROG_MARGIN   progress cap above the command below full stick (0.1)
  XT17_BOUNCE_SCALE  lin_vel_z / base_height scale at full stick (0.5)
  XT17_SPRINT_FLAT   sprint share among flat-column envs (0.9)
  XT17_FLAT_PROP     share of envs on the flat column (it16: 0.35)

See rewards.py and commands.py. LEGS_X_CEIL sets the full-stick progress cap.
"""

import os

from iterations.it16_sprint.env_cfg import sprint_env_cfg

from . import rewards as r17
from .commands import upgrade_twist_to_flat_sprint

SPRINT_FLAT = float(os.environ.get("XT17_SPRINT_FLAT", "0.9"))
FLAT_PROP = os.environ.get("XT17_FLAT_PROP")
W_LAUNCH = float(os.environ.get("XT18_W_LAUNCH", "0"))
W_PAIR = float(os.environ.get("XT19_W_PAIR", "0"))
# it19: penalties that price a bound/gallop, scaled by XT19_FREE_SCALE at full stick
FREE_TERMS = ("soft_landing", "ground_reaction_force_moving", "flat_orientation", "ang_vel_xy")


def fastcap_env_cfg(play: bool = False):
    cfg = sprint_env_cfg(play=play)
    rw = cfg.rewards
    prog = rw["directional_progress"]
    prog.func = r17.two_regime_progress
    for name in ("track_lin_vel_x", "track_lin_vel_x_lin"):
        rw[name].func = r17.one_sided_x(rw[name].func)
    rw["track_avg_lin_vel_xy"].func = r17.one_sided_x(rw["track_avg_lin_vel_xy"].func, ema=True)
    for name in ("lin_vel_z", "base_height"):
        rw[name].func = r17.fast_scaled(rw[name].func)
    if r17.FREE_SCALE != 1.0:
        for name in FREE_TERMS:
            if name in rw:
                rw[name].func = r17.fast_scaled_by(rw[name].func, r17.FREE_SCALE)
    if W_PAIR:
        from mjlab.managers import RewardTermCfg
        rw["pair_contact"] = RewardTermCfg(func=r17.pair_contact, weight=W_PAIR, params={})
    if W_LAUNCH:
        from mjlab.managers import RewardTermCfg
        rw["launch_speed"] = RewardTermCfg(func=r17.launch_speed, weight=W_LAUNCH,
                                           params={"max_rate": prog.params.get("max_progress_rate", 7.0)})
    if not play:
        upgrade_twist_to_flat_sprint(cfg, SPRINT_FLAT)
        if FLAT_PROP is not None:
            subs = cfg.scene.terrain.terrain_generator.sub_terrains
            f = float(FLAT_PROP)
            subs["flat"].proportion = f
            subs["random_rough"].proportion = 1.0 - f
    return cfg
