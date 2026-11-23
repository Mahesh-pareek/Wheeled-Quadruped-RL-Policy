"""it22: it20's cheetah env plus two optional reward terms (both off unless their weight is set).

  XT22_W_ABSERR     weight (negative) of abs_vel_error: command-following below full stick
  XT22_W_WHEELTRQ   weight (negative) of a wheel torque-saturation penalty (the legs already have
                    limit_torque, set through LEGS_W_TRQ; the wheels had none)
  XT22_W_CALFTRQ    weight (negative) of an EXTRA torque-saturation term on the four calf joints only,
                    added on top of limit_torque (so a calf's total weight is LEGS_W_TRQ + this)
  XT22_BUMP_MAX     upper end (m) of the random_rough terrain's bump height range; the stock range
                    is 0.005..0.10.  The terrain curriculum still climbs it in 0.005 steps.

it23 (safety fix for it21's backtester failures; all off unless set):
  XT23_STAIRS       fraction of terrain tiles that are pyramid stairs, split evenly up/down
                    (rise 0.02..XT23_STAIR_MAX m on the difficulty ladder, run 0.20 m); taken
                    proportionally from flat and random_rough
  XT23_STAIR_MAX    top step rise [m], default 0.12
  XT23_MOTOR_MIN    lower end of a per-env motor strength scale drawn at each reset (upper 1.0)
  XT23_W_SIDECOLL   weight of a contact penalty for FL|RL and FR|RR wheel contact
  XT23_W_SIDECLEAR  weight of side_wheel_clearance (front/rear wheel centres closer than 0.22 m)
"""

import os

from mjlab.managers import RewardTermCfg, SceneEntityCfg

from iterations.it20_cheetah.env_cfg import cheetah_env_cfg
from xterra_loco.mjlab.tasks.velocity.mdp import rewards as xr

from . import rewards as r22

W_ABS = float(os.environ.get("XT22_W_ABSERR", "0"))
W_WHEEL_TRQ = float(os.environ.get("XT22_W_WHEELTRQ", "0"))
W_CALF_TRQ = float(os.environ.get("XT22_W_CALFTRQ", "0"))
BUMP_MAX = float(os.environ.get("XT22_BUMP_MAX", "0"))
STAIRS = float(os.environ.get("XT23_STAIRS", "0"))
STAIR_MAX = float(os.environ.get("XT23_STAIR_MAX", "0.12"))
MOTOR_MIN = float(os.environ.get("XT23_MOTOR_MIN", "0"))
W_SIDECOLL = float(os.environ.get("XT23_W_SIDECOLL", "0"))
W_SIDECLEAR = float(os.environ.get("XT23_W_SIDECLEAR", "0"))


def track_env_cfg(play: bool = False):
    cfg = cheetah_env_cfg(play=play)
    if W_ABS:
        cfg.rewards["abs_vel_error"] = RewardTermCfg(
            func=r22.abs_vel_error, weight=W_ABS, params={"command_name": "twist"})
    if W_WHEEL_TRQ:
        cfg.rewards["wheel_torque"] = RewardTermCfg(
            func=xr.torque_reserve, weight=W_WHEEL_TRQ,
            params={"asset_cfg": SceneEntityCfg("robot", joint_names=(".*_wheel_joint",)), "u0": 0.90})
    if W_CALF_TRQ:
        cfg.rewards["calf_torque"] = RewardTermCfg(
            func=xr.torque_reserve, weight=W_CALF_TRQ,
            params={"asset_cfg": SceneEntityCfg("robot", joint_names=(".*_calf_joint",)), "u0": 0.90})
    if BUMP_MAX:
        rough = cfg.scene.terrain.terrain_generator.sub_terrains["random_rough"]
        rough.noise_range = (rough.noise_range[0], BUMP_MAX)
    if STAIRS:
        from mjlab.terrains import BoxInvertedPyramidStairsTerrainCfg, BoxPyramidStairsTerrainCfg
        subs = cfg.scene.terrain.terrain_generator.sub_terrains
        keep = 1.0 - STAIRS
        for sub in subs.values():
            sub.proportion *= keep
        common = dict(proportion=STAIRS / 2, size=(24.0, 24.0), step_height_range=(0.02, STAIR_MAX),
                      step_width=0.20, platform_width=3.0, border_width=1.0)
        subs["stairs_up"] = BoxPyramidStairsTerrainCfg(**common)
        subs["stairs_down"] = BoxInvertedPyramidStairsTerrainCfg(**common)
    if MOTOR_MIN and not play:
        from mjlab.managers import EventTermCfg
        cfg.events["motor_strength"] = EventTermCfg(
            func=r22.motor_strength, mode="reset", params={"scale_range": (MOTOR_MIN, 1.0)})
    if W_SIDECOLL:
        from mjlab.sensor import ContactMatch, ContactSensorCfg
        from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr
        pairs = (("FL_wheel_collision", "RL_wheel_collision"), ("FR_wheel_collision", "RR_wheel_collision"))
        cfg.scene.sensors = (cfg.scene.sensors or ()) + tuple(
            ContactSensorCfg(
                name=f"sidecoll_{i}",
                primary=ContactMatch(mode="geom", entity="robot", pattern=(a,)),
                secondary=ContactMatch(mode="geom", entity="robot", pattern=b),
                fields=("found", "force"), reduce="none", num_slots=1, history_length=4)
            for i, (a, b) in enumerate(pairs))
        for i in range(len(pairs)):
            cfg.rewards[f"side_collision_{i}"] = RewardTermCfg(
                func=gpr.undesired_contacts, weight=W_SIDECOLL,
                params={"sensor_name": f"sidecoll_{i}", "threshold": 1.0})
    if W_SIDECLEAR:
        cfg.rewards["side_wheel_clearance"] = RewardTermCfg(
            func=r22.side_wheel_clearance, weight=W_SIDECLEAR, params={})
    return cfg
