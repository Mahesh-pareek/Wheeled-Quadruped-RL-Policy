"""Reward-weight overrides, XTW_<term>=<weight> (e.g. XTW_directional_progress=2.0). Off unless set.

The Euler-heading gallop (stage 14) holds heading but tops out near 6 m/s at commands 6-7 (stage 13: 6.9); the speed
terms keep their stage-13 weights, so this raises them without touching the code of any term. Applied after every
other hook so it sets the final weight; an unknown term name raises.
"""
import os


def overrides():
    return {k[4:]: float(v) for k, v in os.environ.items() if k.startswith("XTW_")}


def apply(cfg, play: bool = False):
    ov = overrides()
    for name, w in ov.items():
        if name not in cfg.rewards:
            raise KeyError(f"XTW_{name}: no reward term {name!r}")
        cfg.rewards[name].weight = w
    if ov:
        print("[reward_weights]", " ".join(f"{k}={v:g}" for k, v in sorted(ov.items())))
    return cfg
