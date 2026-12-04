"""it10: it9_e's env plus the three gaps measured on the eval MJCF (5 Nov).

1. Wheel physics. it9 trains with wheel armature 20 (donor_env: a locked,
   rigid round foot). The eval MJCF and the robot have armature 0.01 with
   the velocity PD at target 0, so stance wheels roll (~1 rad/s backward).
   it9_e model_1499 cruises at 5.26 m/s with armature 20 in the eval MJCF and
   at 4.67-4.73 m/s with the real 0.01. Set LEGS_WHEEL_ARMATURE=0.01 (read by
   donor_env at import) to train on the real wheel.
2. Exploration noise. it9_e ends at leg std 1.0-1.4 and wheel std 2.3 on a
   0.125/0.25 rad action scale: training behaviour is far from the
   deterministic policy that is evaluated, and the 0.03 rad/s yaw bias the
   heading terms are meant to remove is buried under noise-driven yaw.
   XT_ENTROPY / XT_STD_MAX in rl.py, and the std reset in pad_ckpt.py.
3. Heading observability (XT10_FEAT=1): ``features.heading_feat`` appended
   to actor and critic. See features.py.
"""

import os

from mjlab.managers.observation_manager import ObservationTermCfg

from iterations.it9_straight.env_cfg import straight_env_cfg

from .features import heading_feat
from .rewards import capped_directional_progress, lateral_wheel_clearance

FEAT = os.environ.get("XT10_FEAT", "0") == "1"
TAU_I = float(os.environ.get("XT10_TAU_I", "4.0"))
TAU_E = float(os.environ.get("XT10_TAU_E", "0.5"))
GATE_V0 = float(os.environ.get("XT10_GATE_V0", "0.0"))  # features.speed_gate; 0 = off
SPEED_X_MAX = os.environ.get("XT10_X_MAX")   # curriculum ceiling (donor: 6.0)
# Wheel assist: give the wheel actions a velocity scale [rad/s per unit]
# (donor_env sets 0, so the wheel target is always 0 and the stance wheel
# only brakes). A wheel turning forward in stance lengthens the stride by
# omega * r without more calf speed, and the calves already run at p95
# 8.6-8.7 of 9.52 rad/s at 5 m/s. Pair with pad_ckpt.py --zero_wheel_out so
# the warm-started policy starts at exactly the donor's behaviour.
WHEEL_SCALE = os.environ.get("XT10_WHEEL_SCALE")
# Trunk COM shift range in x/y [m] for the payload event (inherited +-0.025).
# The scorecard's 5 kg payload 7 cm off centre moves the trunk COM ~2.7 cm,
# just past the trained band, and that is where it10 drifts most.
COM_XY = os.environ.get("XT10_COM_XY")
# Left/right wheel contact (rewards.py): sensor + contact penalty per pair at
# XT10_W_LATCOLL, and the clearance shaping at XT10_W_LATCLEAR. 0 = off.
W_LATCOLL = float(os.environ.get("XT10_W_LATCOLL", "0"))
W_LATCLEAR = float(os.environ.get("XT10_W_LATCLEAR", "0"))
LAT_CALF = os.environ.get("XT10_LAT_CALF", "0") == "1"
# Backtester badterrain_hs on it11_b_700: cmd_swerve at 4.5 m/s ends in
# FR_calf_collision1 <-> trunk_collision at 1745 N, a pair no sensor covered.
CALF_TRUNK = os.environ.get("XT10_CALF_TRUNK", "0") == "1"
PROG_REL = os.environ.get("XT10_PROG_REL")   # rewards.capped_directional_progress


def heading_env_cfg(play: bool = False):
    cfg = straight_env_cfg(play=play)
    if FEAT:
        params = {"command_name": "twist", "tau_i": TAU_I, "tau_e": TAU_E,
                  "gate_v0": GATE_V0}
        for group in ("actor", "critic"):
            cfg.observations[group].terms["heading_feat"] = ObservationTermCfg(
                func=heading_feat, params=params, clip=(-100.0, 100.0))
    if WHEEL_SCALE is not None:
        for leg in ("FL", "FR", "RL", "RR"):
            cfg.actions[f"Vel_{leg}"].scale = {".*_wheel_joint": float(WHEEL_SCALE)}
    if W_LATCOLL:
        from mjlab.managers import RewardTermCfg
        from mjlab.sensor import ContactMatch, ContactSensorCfg
        from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr
        pairs = (("FL_wheel_collision", "FR_wheel_collision"),
                 ("RL_wheel_collision", "RR_wheel_collision"))
        if LAT_CALF:
            # Backtester vxmax on it10_sfw_500: min self-clearance 1.5 cm,
            # RL_calf_collision3 | RR_wheel_collision -- a cross pair.
            pairs = pairs + (("RL_wheel_collision", "RR_calf_collision3"),
                             ("RR_wheel_collision", "RL_calf_collision3"),
                             ("FL_wheel_collision", "FR_calf_collision3"),
                             ("FR_wheel_collision", "FL_calf_collision3"))
        if CALF_TRUNK:
            pairs = pairs + tuple((f"{leg}_calf_collision1", "trunk_collision")
                                  for leg in ("FL", "FR", "RL", "RR"))
        sensors = tuple(
            ContactSensorCfg(
                name=f"latcoll_{i}",
                primary=ContactMatch(mode="geom", entity="robot", pattern=(a,)),
                secondary=ContactMatch(mode="geom", entity="robot", pattern=b),
                fields=("found", "force"), reduce="none", num_slots=1, history_length=4,
            )
            for i, (a, b) in enumerate(pairs))
        cfg.scene.sensors = (cfg.scene.sensors or ()) + sensors
        for i in range(len(pairs)):
            cfg.rewards[f"lat_collision_{i}"] = RewardTermCfg(
                func=gpr.undesired_contacts, weight=W_LATCOLL,
                params={"sensor_name": f"latcoll_{i}", "threshold": 1.0})
    if W_LATCLEAR:
        from mjlab.managers import RewardTermCfg
        cfg.rewards["lateral_wheel_clearance"] = RewardTermCfg(
            func=lateral_wheel_clearance, weight=W_LATCLEAR, params={})
    if PROG_REL is not None and "directional_progress" in cfg.rewards:
        term = cfg.rewards["directional_progress"]
        term.func = capped_directional_progress
        term.params = {**term.params, "rel_cap": float(PROG_REL)}
    if COM_XY is not None and "base_inertia" in cfg.events:
        c = float(COM_XY)
        p = cfg.events["base_inertia"].params
        p["t1_range"], p["t2_range"] = (-c, c), (-c, c)
    if not play and SPEED_X_MAX is not None:
        cfg.curriculum["speed_levels"].params["x_max"] = float(SPEED_X_MAX)
    return cfg
