import os

from mjlab.envs import ManagerBasedRlEnvCfg
from mjlab.managers import RewardTermCfg

from iterations.it1_leg_unlock.env_cfg import GATED_FLOORS

from .rewards import (froude_speed, heading_hold, peak_wheel_force, track_lat_stride_exp,
                      track_yaw_stride_exp, yaw_rate_error)

# Leg gait band: trot-to-gallop transition, Fr 2.0-3.5 (2.80-3.71 m/s at 0.40 m).
GATE_LO, GATE_HI = froude_speed(2.0), froude_speed(3.5)
SPEED_X_START = float(os.environ.get("XT_SPEED_X_START", "4.5"))
WEIGHTS = {
    "yaw_rate_error": float(os.environ.get("XT_W_YAW", "-0.5")),
    "heading_hold": float(os.environ.get("XT_W_HEADING", "-1.0")),
    "peak_wheel_force": float(os.environ.get("XT_W_PEAK", "-0.5")),
    "excess_speed": float(os.environ.get("XT_W_EXCESS", "2.0")),
}
# Penalties set to the donor's own training values at ALL speeds. The first
# smoke run kept it1's full-strength smoothness / action-rate and
# wheel-lift penalties below the leg band to force rolling at low speed; the
# donor has never rolled, so it destabilised (unsafe_tilt), the fall rate hit
# 1.0 and the cap fell 4.5 -> 3.2. Rolling at low speed needs a policy that can
# roll: deferred to it8 (rolling + running experts).
DONOR_MATCHED = {"action_rate": -0.01, "smoothness": -0.005}
DONOR_ABSENT = ("wheel_air_dwell", "wheel_contact_cycles")


def legs_robust_env_cfg(play: bool = False) -> ManagerBasedRlEnvCfg:
    # it7 was built on it5_robust_efficient and it6_trot's rewards, which are not in this repository. Import them only
    # here, so this module (and every later stage that uses it7's rewards) loads without them.
    try:
        from iterations.it5_robust_efficient.env_cfg import robust_efficient_env_cfg
        from iterations.it6_trot.rewards import excess_speed, stride_air
    except ModuleNotFoundError as e:
        raise ModuleNotFoundError(
            "it7's own environment builds on iterations/it5_robust_efficient and iterations/it6_trot/rewards.py, which "
            "are not in this repository; later stages use only it7's rewards (iterations.it7_legs_robust.rewards), "
            "which do not need them") from e
    cfg = robust_efficient_env_cfg(play=play)
    for name in GATED_FLOORS:
        cfg.rewards[name].params.update(v_lo=GATE_LO, v_hi=GATE_HI)
    for name, weight in DONOR_MATCHED.items():
        cfg.rewards[name].weight = weight
        cfg.rewards[name].params["floor"] = 1.0
    for name in DONOR_ABSENT:
        cfg.rewards[name].weight = 0.0
    air = cfg.rewards["stride_air_time"]
    air.func = stride_air
    air.params = {"sensor_name": "wheels_ground_contact", "max_air": 0.3, "v_lo": GATE_LO, "v_hi": GATE_HI}

    yaw = cfg.rewards["track_ang_vel_z"]
    yaw.func, yaw.weight = track_yaw_stride_exp, 1.5
    yaw.params = {"command_name": "twist", "k": 0.4, "std_min": 0.1, "std_max": 0.5}
    lat = cfg.rewards["track_lin_vel_y"]
    lat.func = track_lat_stride_exp
    lat.params = {"command_name": "twist", "k": lat.params.get("k", 0.4),
                  "std_min": lat.params.get("std_min", 0.25), "std_max": lat.params.get("std_max", 1.0)}

    cfg.rewards["yaw_rate_error"] = RewardTermCfg(func=yaw_rate_error, weight=WEIGHTS["yaw_rate_error"])
    cfg.rewards["heading_hold"] = RewardTermCfg(func=heading_hold, weight=WEIGHTS["heading_hold"])
    cfg.rewards["peak_wheel_force"] = RewardTermCfg(func=peak_wheel_force, weight=WEIGHTS["peak_wheel_force"],
                                                    params={"sensor_name": "wheels_ground_contact", "limit_bw": 2.0})
    cfg.rewards["excess_speed"] = RewardTermCfg(func=excess_speed, weight=WEIGHTS["excess_speed"],
                                                params={"ceiling": 3.3, "v_lo": GATE_LO, "v_hi": GATE_HI})
    if play:
        return cfg
    cfg.commands["twist"].ranges.ang_vel_z = (-1.5, 1.5)
    cfg.curriculum["speed_levels"].params["x_start"] = SPEED_X_START
    return cfg
