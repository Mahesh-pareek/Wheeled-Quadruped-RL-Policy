"""it16: it14's env (it11_b's knobs + the zero-command stance term) plus

  XT16_SPRINT        share of episodes drawn as held full-stick sprints from a
                     standing start (commands.py; default 0.3)
  XT16_SPRINT_BAND   sprint command uniform on [cap - band, cap] (default 1.0)
  XT16_EPISODE_S     episode length; 20 s covers the ~18 s dash (it11_b: 14)
  XT16_W_SPIN        weight of rewards.wheel_touchdown_spin (0 = off)

The forward curriculum ceiling is XT10_X_MAX (it11_b: 6.0).
"""

import os

from mjlab.managers import RewardTermCfg

from iterations.it14_hwlimits.env_cfg import hwlimits_env_cfg

from .commands import upgrade_twist_to_sprint
from .rewards import wheel_touchdown_spin

SPRINT = float(os.environ.get("XT16_SPRINT", "0.3"))
SPRINT_BAND = float(os.environ.get("XT16_SPRINT_BAND", "1.0"))
EPISODE_S = float(os.environ.get("XT16_EPISODE_S", "20.0"))
W_SPIN = float(os.environ.get("XT16_W_SPIN", "0"))


def sprint_env_cfg(play: bool = False):
    cfg = hwlimits_env_cfg(play=play)
    if not play:
        upgrade_twist_to_sprint(cfg, SPRINT, SPRINT_BAND)
        cfg.episode_length_s = EPISODE_S
    if W_SPIN:
        cfg.rewards["wheel_touchdown_spin"] = RewardTermCfg(
            func=wheel_touchdown_spin, weight=W_SPIN, params={})
    return cfg
