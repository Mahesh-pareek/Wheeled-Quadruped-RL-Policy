"""it14: it10_heading's env (all XT_/XT10_ knobs as for it11_b) plus the
three hardware-audit fixes in rewards.py. Every XT14_ weight defaults to 0,
which reproduces it10_heading exactly. Warm-start from it11_b model_600: the
observation and action layout is unchanged, so no padding is needed.

Problem 1, calf speed and the knee stop:
  XT14_W_CALF_VEL    calf speed shoulder, 0 at XT14_CALF_W0 (0.9 x no-load =
                     8.56 rad/s), 1 at the 9.52 rad/s no-load speed.
  XT14_W_CALF_STOP   calf extension barrier, 1 at the -0.86 hard stop, 0 at
                     XT14_CALF_MARGIN (0.10 rad) inside it.
Problem 2, wheel command past the envelope:
  XT14_W_WHEEL_CMD   dead zone on the raw wheel action above XT14_WHEEL_CMD_CEIL
                     (default 40 rad/s) / scale (action_saturation_l2_term),
                     i.e. on the demand the deploy clip would otherwise cut.
                     it14_a/b used 40; targets of 40-45 are inside the motor
                     envelope and carry most of the stance wheel thrust, so
                     it14_c/d use 44 (never at the 45 clip).
  XT14_W_WHEEL_VEL   wheel speed shoulder, 0 at XT14_WHEEL_CEIL - 4, 1 at
                     XT14_WHEEL_CEIL (40 rad/s, the usable ceiling).
Problem 3, zero-command crouch:
  XT14_W_STANCE      rewards.zero_cmd_stance (joint L1 + 10 x |height error|).
  XT14_POSE_DEFAULT  share of envs whose base-pose command is the nominal pose
                     (it11_b: 0.3). Deploy always sends the nominal pose.
  XT14_STANDING      share of zero-twist envs (it11_b: 0.15).
"""

import os

from mjlab.managers import RewardTermCfg
from mjlab.managers.scene_entity_config import SceneEntityCfg

from iterations.it10_heading.env_cfg import WHEEL_SCALE, heading_env_cfg
from xterra_loco.mjlab.assets.dhav1w.dhav1w_constants import KNEE_NO_LOAD_SPEED
from xterra_loco.mjlab.tasks.velocity.mdp import rewards as xr

from .rewards import speed_shoulder, upper_stop_barrier, zero_cmd_stance


def _f(name, default="0"):
    return float(os.environ.get(name, default))


W_CALF_VEL = _f("XT14_W_CALF_VEL")
CALF_W0 = _f("XT14_CALF_W0", str(0.9 * KNEE_NO_LOAD_SPEED))
W_CALF_STOP = _f("XT14_W_CALF_STOP")
CALF_MARGIN = _f("XT14_CALF_MARGIN", "0.10")
W_WHEEL_CMD = _f("XT14_W_WHEEL_CMD")
WHEEL_CEIL = _f("XT14_WHEEL_CEIL", "40.0")   # usable ceiling [rad/s]
WHEEL_CMD_CEIL = _f("XT14_WHEEL_CMD_CEIL", str(WHEEL_CEIL))
W_WHEEL_VEL = _f("XT14_W_WHEEL_VEL")
W_STANCE = _f("XT14_W_STANCE")
POSE_DEFAULT = os.environ.get("XT14_POSE_DEFAULT")
STANDING = os.environ.get("XT14_STANDING")

CALVES = SceneEntityCfg("robot", joint_names=(".*_calf_joint",))
WHEELS = SceneEntityCfg("robot", joint_names=(".*_wheel_joint",))
LEGS = SceneEntityCfg("robot", joint_names=(".*_hip_joint", ".*_thigh_joint", ".*_calf_joint"))


def hwlimits_env_cfg(play: bool = False):
    cfg = heading_env_cfg(play=play)
    if W_CALF_VEL:
        cfg.rewards["calf_speed"] = RewardTermCfg(
            func=speed_shoulder, weight=W_CALF_VEL,
            params={"asset_cfg": CALVES, "w0": CALF_W0, "w1": KNEE_NO_LOAD_SPEED})
    if W_CALF_STOP:
        cfg.rewards["calf_stop"] = RewardTermCfg(
            func=upper_stop_barrier, weight=W_CALF_STOP,
            params={"asset_cfg": CALVES, "margin": CALF_MARGIN})
    if W_WHEEL_CMD:
        assert WHEEL_SCALE is not None, "XT14_W_WHEEL_CMD needs XT10_WHEEL_SCALE"
        cfg.rewards["wheel_demand"] = RewardTermCfg(
            func=xr.action_saturation_l2_term, weight=W_WHEEL_CMD,
            params={"action_term_names": ("Vel_FL", "Vel_FR", "Vel_RL", "Vel_RR"),
                    "threshold": WHEEL_CMD_CEIL / float(WHEEL_SCALE), "max_excess": 4.0})
    if W_WHEEL_VEL:
        cfg.rewards["wheel_speed"] = RewardTermCfg(
            func=speed_shoulder, weight=W_WHEEL_VEL,
            params={"asset_cfg": WHEELS, "w0": WHEEL_CEIL - 4.0, "w1": WHEEL_CEIL})
    if W_STANCE:
        cfg.rewards["zero_cmd_stance"] = RewardTermCfg(
            func=zero_cmd_stance, weight=W_STANCE, params={"asset_cfg": LEGS})
    if POSE_DEFAULT is not None:
        cfg.commands["base_pose"].rel_default_envs = float(POSE_DEFAULT)
    if not play and STANDING is not None:
        cfg.commands["twist"].rel_standing_envs = float(STANDING)
    return cfg
