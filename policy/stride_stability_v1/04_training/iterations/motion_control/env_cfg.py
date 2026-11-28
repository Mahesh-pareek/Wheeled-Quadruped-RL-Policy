import dataclasses
import os
from mjlab.managers import EventTermCfg, RewardTermCfg
from mjlab.managers.metrics_manager import MetricsTermCfg
from iterations.constraint_control.env_cfg import env_cfg as base_cfg
from .commands import MotionCommandCfg
from .config import experiment_arm, settings_from_environment
from . import events, rewards


def env_cfg(play=False):
    cfg = base_cfg(play=play)
    if os.environ.get("STOP_TRAINING") == "1":
        cfg.episode_length_s = 26.0
    arm = experiment_arm()
    motion = settings_from_environment()
    if os.environ.get("STRIDE_PROFILE") != "fast" or os.environ.get("STRIDE_DEFAULT_POSE") != "1":
        raise ValueError("Motion comparison requires fast profile and nominal pose commands")
    old = cfg.commands["twist"]
    cfg.commands["twist"] = MotionCommandCfg(
        **{f.name: getattr(old, f.name) for f in dataclasses.fields(old) if f.init}, motion=motion)
    # This is the only difference between the two arms. All motor, collision,
    # height, severe-tilt, stance, launch and speed objectives stay unchanged.
    if arm == "corridor":
        cfg.rewards.pop("flat_orientation")
        cfg.rewards.pop("ang_vel_xy")
        cfg.rewards["body_motion_corridor"] = RewardTermCfg(
            func=rewards.corridor, weight=motion.reward_weight, params={"motion": motion})
    if not play:
        if os.environ.get("STRIDE_PAYLOAD") != "rigid":
            raise ValueError("Loaded lanes require rigid payload modelling")
        payload = cfg.events["base_inertia"]
        cfg.events["base_inertia"] = dataclasses.replace(payload,
            func=events.payload_with_loaded_lanes, params={**payload.params, "motion": motion})
        if os.environ.get("STOP_TRAINING") == "1":
            cfg.events["base_inertia"].params["height"] = .17
        push = cfg.events["push_robot"]
        cfg.events["push_robot"] = dataclasses.replace(push, func=events.ordinary_push,
            params={**push.params, "push_func": push.func, "motion": motion})
        shared = {"motion": motion}
        if "asset_cfg" in push.params:
            shared["asset_cfg"] = push.params["asset_cfg"]
        cfg.events["motion_push_reset"] = EventTermCfg(func=events.reset_push_schedule,
            mode="reset", params={"motion": motion})
        cfg.events["motion_loaded_push"] = EventTermCfg(func=events.scheduled_loaded_push,
            mode="step", params=shared)
    for index, name in enumerate(("roll_deg", "pitch_deg", "body_wx_rad_s", "body_wy_rad_s")):
        for kind in ("cost", "active", "capped", "absolute", "square"):
            cfg.metrics[f"motion_{name}_{kind}"] = MetricsTermCfg(func=rewards.component_metric,
                params={"motion": motion, "index": index, "kind": kind})
    cfg.metrics["motion_corridor_counterfactual"] = MetricsTermCfg(
        func=rewards.corridor, params={"motion": motion})
    cfg.metrics["motion_applied_reward_share"] = MetricsTermCfg(func=rewards.reward_share, params={"arm": arm})
    cfg.metrics["motion_loaded_push_count"] = MetricsTermCfg(func=rewards.push_count)
    for kind in ("fired", "delta_v"):
        cfg.metrics[f"motion_loaded_push_{kind}"] = MetricsTermCfg(
            func=rewards.push_event_metric, params={"kind": kind})
    return cfg
