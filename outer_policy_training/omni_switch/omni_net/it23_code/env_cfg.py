"""it23: it20's cheetah env (run with the it21_b knob set) plus one change,
off by default:

  XT23_OMNI_W=<w>     weight of rewards.omni_track, a graded lateral / yaw
                      tracking term with slope at zero response (0 = off: the
                      env is exactly it20's). Variants a/b/c = 0.5 / 1.0 / 2.0.
  XT23_OMNI_LANE      share of resampled non-sprint, non-standing envs given a
                      vx = 0 lateral / yaw / both command (default 0.25); only
                      used when XT23_OMNI_W > 0.

Campaign 01 (results/research_loop/campaign_01_low-speed-omni-tracking).
"""

import os

from mjlab.managers import RewardTermCfg

from iterations.it20_cheetah.env_cfg import cheetah_env_cfg

from . import rewards as r23
from .commands import upgrade_twist_to_omni

W_OMNI = float(os.environ.get("XT23_OMNI_W", "0"))
LANE = float(os.environ.get("XT23_OMNI_LANE", "0.25"))


def omni_env_cfg(play: bool = False):
    cfg = cheetah_env_cfg(play=play)
    if W_OMNI:
        cfg.rewards["omni_track"] = RewardTermCfg(func=r23.omni_track, weight=W_OMNI, params={})
        if not play:
            upgrade_twist_to_omni(cfg, LANE)
    return cfg
