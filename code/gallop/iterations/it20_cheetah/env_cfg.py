"""it20: it17's fastcap env (run with it17/it18 COMMON knobs) plus

  XT20_CLOCK=1        gait_clock appended to actor and critic observations
  XT20_W_REF          weight of bound_reference (fades over XT20_REF_ITERS)
  XT20_W_PAIR         weight of pair_contact
  XT20_W_LAUNCH       weight of launch_speed (first XT20_LAUNCH_S s)
  XT20_W_SPIN         weight of capped_spin (negative), rim cap XT20_RIM_CAP
  XT20_FREE_SCALE     full-stick scale of the terms that price a bound/gallop
  XT20_ROLL=lo:hi     wheel contacts compiled with condim 6 (torsional 0.02, as
                      in the backtester scenes) and rolling friction drawn per
                      env at startup from [lo, hi] m. Training otherwise uses
                      condim 3, i.e. no rolling resistance, while the
                      backtester's floor has rolling 0.01: on it18_f m300 that
                      alone costs 1.37 s (0 kg) and 3.36 s (5 kg) of the 100 m.
                      Keep lo > 0: mujoco_warp warns rolling < MJ_MINMU with
                      condim 6 may give NaN.

See rewards.py and DESIGN.md. Leave XT16_W_SPIN at 0 with XT20_W_SPIN: the
uncapped it16 term taxes every flight phase.
"""

import dataclasses
import os

from mjlab.envs.mdp.dr import geom_friction
from mjlab.managers import EventTermCfg, RewardTermCfg, SceneEntityCfg
from mjlab.managers.observation_manager import ObservationTermCfg

from iterations.it17_fastcap.env_cfg import fastcap_env_cfg

from . import rewards as r20

CLOCK = os.environ.get("XT20_CLOCK", "0") == "1"
W_REF = float(os.environ.get("XT20_W_REF", "0"))
W_PAIR = float(os.environ.get("XT20_W_PAIR", "0"))
W_LAUNCH = float(os.environ.get("XT20_W_LAUNCH", "0"))
W_SPIN = float(os.environ.get("XT20_W_SPIN", "0"))
FREE_SCALE = float(os.environ.get("XT20_FREE_SCALE", "1.0"))
ROLL = os.environ.get("XT20_ROLL")
TORSIONAL = 0.02
WHEEL_GEOMS = tuple(f"{w}_wheel_collision" for w in ("FL", "FR", "RL", "RR"))
FREE_TERMS = ("soft_landing", "ground_reaction_force_moving", "flat_orientation", "ang_vel_xy")


def cheetah_env_cfg(play: bool = False):
    cfg = fastcap_env_cfg(play=play)
    rw = cfg.rewards
    if CLOCK:
        for group in ("actor", "critic"):
            cfg.observations[group].terms["gait_clock"] = ObservationTermCfg(func=r20.gait_clock, params={})
    if FREE_SCALE != 1.0:
        for name in FREE_TERMS:
            if name in rw:
                rw[name].func = r20.fast_scaled_by(rw[name].func, FREE_SCALE)
    max_rate = rw["directional_progress"].params.get("max_progress_rate", 7.0)
    for name, func, w, params in (("bound_reference", r20.bound_reference, W_REF, {}),
                                  ("pair_contact", r20.pair_contact, W_PAIR, {}),
                                  ("launch_speed", r20.launch_speed, W_LAUNCH, {"max_rate": max_rate}),
                                  ("capped_spin", r20.capped_spin, W_SPIN, {})):
        if w:
            rw[name] = RewardTermCfg(func=func, weight=w, params=params)
    if ROLL:
        lo, hi = (float(x) for x in ROLL.split(":"))
        robot = cfg.scene.entities["robot"]
        cols = []
        for c in robot.collisions:
            key = next((k for k in (c.condim or {}) if "wheel" in k), None)
            if key is not None:
                sliding = c.friction[key][0]
                c = dataclasses.replace(c, condim={**c.condim, key: 6},
                                        friction={**c.friction, key: (sliding, TORSIONAL, hi)})
            cols.append(c)
        robot.collisions = tuple(cols)
        cfg.events["wheel_rolling_friction"] = EventTermCfg(
            func=geom_friction, mode="startup",
            params={"asset_cfg": SceneEntityCfg("robot", geom_names=WHEEL_GEOMS),
                    "ranges": (lo, hi), "axes": [2], "operation": "abs"})
    return cfg
