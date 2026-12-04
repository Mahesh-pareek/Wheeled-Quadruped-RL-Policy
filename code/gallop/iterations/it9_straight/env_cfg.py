"""it9: legs_v5lim's own training env plus pressure against heading drift.

it7 moved the donor into a different env (unlocked wheels, it5 penalties) and
the fleet fell over (smoke run 1: fall rate 0.9998 by iteration 299). it9 keeps
the env the donor was trained in, rebuilt from the legs_only source in
``donor_env/`` with the knobs the v5lim run ran with, and changes only what
bears on going straight. ``check_gates.py`` verifies the rebuild against the
donor's ``params/env.yaml`` before any training.

What the donor's env lets through (backtester, badterrain_hs, 36 cases):

* Steady CCW bias with yaw command 0: mean yaw-rate error +0.05..+0.2 rad/s,
  165-186 deg of heading change on slope-up and asymmetric-payload cases.
* ``track_ang_vel_z`` is an exp kernel (weight 0.5, std 0.1-0.25): a 0.1 rad/s
  bias still scores 0.85 of the maximum.
* Half the envs get a heading P-controller command (``rel_heading_envs`` 0.5),
  so in training the command itself steers the drift back; the backtester and
  the dash hold wz = 0 open loop.
* The bound oscillates yaw by ~0.3 rad/s within every stride. An
  instantaneous |wz| term (legs_only v6/v7 ``yaw_hold``) mostly prices
  that oscillation and has barely moved in 1,100 iterations; the bias is
  what integrates into a circle.

Changes:

* ``heading_hold`` -1.0: |integrated heading error| since the last command
  change (it7), i.e. the drift a pilot would have to fight.
* ``yaw_rate_error`` -0.5: |stride-averaged wz - cmd| (EMA tau 0.3 s), linear,
  so the bias keeps a gradient where the exp kernel is flat.
* Command mix: heading-controlled envs 0.5 -> 0.2, straight forward envs
  (vy = wz = 0) 0.2 -> 0.4, the dash's command.
* Mirror loss in rl.py: the hind pair runs 0.42 of a cycle apart instead of
  0.50, an asymmetry an equivariant actor cannot hold.
"""

import math
import os
import sys
from pathlib import Path

from mjlab.envs import ManagerBasedRlEnvCfg
from mjlab.managers import RewardTermCfg
from mjlab.terrains import HfPyramidSlopedTerrainCfg

from iterations.it7_legs_robust.rewards import heading_hold, yaw_rate_error

from .rewards import heading_hold_long, wheel_clearance

# The knobs legs-v5lim.out records for the donor's run. donor_env reads
# them at import time, so they are set before the import below.
DONOR_KNOBS = {
    "LEGS_TERRAIN": "mixed",
    "LEGS_LIMIT_PEN": "1",
    "LEGS_W_POS": "-5.0",
    "LEGS_W_VEL": "-0.3",
    "LEGS_W_TRQ": "-0.15",
}
for _k, _v in DONOR_KNOBS.items():
    os.environ.setdefault(_k, _v)
# The donor's own yaw experiments (v6/v7) stay off; it9 adds its own terms.
os.environ["LEGS_YAW_FIX"] = "0"

sys.path.insert(0, str(Path(__file__).resolve().parent / "donor_env"))
from register import legs_only_cfg  # noqa: E402

# The donor finished with its speed cap at 5.0. A warm start resets the
# curriculum, and speed_from_tracking uses x_min as both start and floor.
SPEED_X_START = float(os.environ.get("XT_SPEED_X_START", "4.5"))
WEIGHTS = {
    "heading_hold": float(os.environ.get("XT_W_HEADING", "-1.0")),
    "yaw_rate_error": float(os.environ.get("XT_W_YAW", "-0.5")),
}
REL_HEADING_ENVS = float(os.environ.get("XT_REL_HEADING", "0.2"))
REL_FORWARD_ENVS = float(os.environ.get("XT_REL_FORWARD", "0.4"))
SLOPES = os.environ.get("XT_SLOPES", "0") == "1"
SLOPE_DEG = float(os.environ.get("XT_SLOPE_DEG", "15"))
# Self-collision fix (it9_c). Off by default so it9_a / it9_b, which re-import
# this file on every run start, keep their exact env. See rewards.py.
W_CLEARANCE = float(os.environ.get("XT_W_CLEARANCE", "0.0"))
CLEARANCE_MARGIN = float(os.environ.get("XT_CLEARANCE_MARGIN", "0.05"))
W_SELFCOLL = os.environ.get("XT_W_SELFCOLL")  # donor: -1.0 per pair
# Donor pushes are +-0.6 m/s in x/y; the scorecard's 250 N x 0.1 s push is
# ~1.1 m/s on this robot, and its left/front pushes at 5 m/s self-collide.
PUSH_XY = os.environ.get("XT_PUSH_XY")
# it9_d: heading reference that survives vx resamples (rewards.heading_hold_long).
HEADING_LONG = os.environ.get("XT_HEADING_LONG", "0") == "1"
HEADING_TAU = float(os.environ.get("XT_HEADING_TAU", "8.0"))


def straight_env_cfg(play: bool = False, anti_circling: bool = True) -> ManagerBasedRlEnvCfg:
    cfg = legs_only_cfg(play=play)
    # The donor's env.yaml has 24 m tiles; donor_env's terrain cfgs default to 10 m.
    for sub in cfg.scene.terrain.terrain_generator.sub_terrains.values():
        sub.size = (24.0, 24.0)
    if not anti_circling:
        return cfg
    if SLOPES:
        # The donor never saw a slope. On the 12 deg backtester slopes the it9
        # smoke checkpoint flipped from +175 to -108 deg of turning: nothing in
        # the flat/rough mix constrains heading under a lateral gravity
        # component. Gentle pyramids, both directions, up to SLOPE_DEG on the
        # terrain ladder, taken from flat (0.35 -> 0.25) and rough (0.65 -> 0.45).
        gen = cfg.scene.terrain.terrain_generator
        tan = math.tan(math.radians(SLOPE_DEG))
        gen.sub_terrains["flat"].proportion -= 0.10
        gen.sub_terrains["random_rough"].proportion -= 0.20
        for name, inverted in (("hf_pyramid_slope", False), ("hf_pyramid_slope_inv", True)):
            gen.sub_terrains[name] = HfPyramidSlopedTerrainCfg(
                proportion=0.15, size=(24.0, 24.0), slope_range=(0.0, tan),
                platform_width=3.0, inverted=inverted, horizontal_scale=0.2,
            )
    for name, weight in WEIGHTS.items():
        func = heading_hold if name == "heading_hold" else yaw_rate_error
        if name == "heading_hold" and HEADING_LONG:
            func = heading_hold_long
        params = {"tau": HEADING_TAU} if func is heading_hold_long else {}
        cfg.rewards[name] = RewardTermCfg(func=func, weight=weight, params=params)
    if W_CLEARANCE:
        cfg.rewards["wheel_clearance"] = RewardTermCfg(
            func=wheel_clearance, weight=W_CLEARANCE, params={"margin": CLEARANCE_MARGIN})
    if W_SELFCOLL is not None:
        for name, term in cfg.rewards.items():
            if name.startswith("self_collision_"):
                term.weight = float(W_SELFCOLL)
    if PUSH_XY is not None and "push_robot" in cfg.events:
        v = float(PUSH_XY)
        ranges = cfg.events["push_robot"].params["velocity_range"]
        ranges["x"], ranges["y"] = (-v, v), (-v, v)
    if play:
        return cfg
    twist = cfg.commands["twist"]
    twist.rel_heading_envs = REL_HEADING_ENVS
    twist.rel_forward_envs = REL_FORWARD_ENVS
    cfg.curriculum["speed_levels"].params["x_min"] = SPEED_X_START
    return cfg
