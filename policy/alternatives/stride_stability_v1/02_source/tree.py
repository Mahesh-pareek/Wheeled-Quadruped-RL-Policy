"""Assemble the optional stability candidate, without changing the default tree.

Thirteen frozen shared networks come from policy/nets; two candidate actors
come from actors/. StopSelector and SpeedBlend keep independent actor state.
The inherited routing uses recovery_min_speed=6, probe_after_s=3 and warmup=0.
The outer LatchedAccelerationClamp forecasts25ms once fast running is requested.
SETTINGS below retain the original defaults; build applies candidate overrides.
"""
import json
from pathlib import Path
from typing import Dict

import torch
import yaml

from stop_selector import StopSelector
from speed_blend import SpeedBlend
from latched_acceleration_clamp import LatchedAccelerationClamp

from blocks import (BrakeRamp, Clamp, InputClip, PoseControl, SlowNet, SlowOrStride, SpeedBands, StrideRetry,
                    StrideV3, input_clip_ranges)

SETTINGS = {
    "slow_net": {"on_lo": 1.4, "on_hi": 2.2, "roll_k": 0.7, "hold_s": 1.0, "in_s": 0.1, "out_s": 0.4},
    "pose_control": {"scales": [0.06, 0.08, 0.06], "crouch_only": True},
    "stride": {"threshold": 0.9, "warmup_s": 1.5, "terrain_low": 7.0, "terrain_high": 7.5, "low_grip_cap": 5.5,
               "sprint_rise": 0.05, "sprint_guard_tilt": 0.4, "sprint_guard_rate": 10.5,
               "sprint_guard_innovation": 0.095, "recovery_forward_cap": 3.0, "recovery_min_speed": 7.0,
               "recovery_confidence_threshold": 0.35},
    "stride_sprint_conf": [0, 1, 2],     # which sprint-confidence classifiers are used (their minimum)
    "stride_grip": [0, 1, 2],            # which grip classifiers are used (their minimum)
    "stride_retry": {"warmup": 75, "retry_s": 1.5},
    "slow_or_stride": {"sw_lo": 2.0, "sw_hi": 2.5, "fade_s": 0.2, "wheel_gain": 2.0, "decay": 3.0, "rev_min": -0.5},
    "brake_ramp": {"decel": 3.0, "span": 2.4, "gate": 2.5},
    "speed_bands": {"lo_up": 1.5, "lo_dn": 1.2, "hi_up": 6.5, "hi_dn": 6.0, "decel": 3.0, "fade_s": 0.2},
    "clamp": {"cap": 1.0},
}


def merged(over: Dict) -> Dict:
    s = json.loads(json.dumps(SETTINGS))
    for k, v in (over or {}).items():
        if isinstance(v, dict):
            s[k].update(v)
        else:
            s[k] = v
    return s


def build(nets: Path, deploy: Dict, consts: Dict, over: Dict = None) -> torch.nn.Module:
    s = merged({"stride": {"recovery_min_speed": 6.0, "probe_after_s": 3.0}, "stride_retry": {"warmup": 0}})
    if over:
        for k, v in over.items():
            s[k].update(v) if isinstance(v, dict) else s.update({k: v})
    L = lambda name: torch.jit.load(str(nets / f"{name}.pt"), map_location="cpu")
    slow = SlowNet(L("slow_calm"), L("slow_shove"), **s["slow_net"])
    actors = Path(__file__).resolve().parent / "actors"
    S = lambda: torch.jit.load(str(actors / "stop_control.pt"), map_location="cpu")
    moving = torch.jit.load(str(actors / "moving_control.pt"), map_location="cpu")
    base = PoseControl(StopSelector(moving, S()), L("stride_pose"), **s["pose_control"])
    stride = StrideV3(base, SpeedBlend(S(), L("stride_robust"), 0.25), L("stride_sprint"), L("stride_recovery"),
                      [L(f"stride_sprint_conf_{i}") for i in s["stride_sprint_conf"]],
                      [L(f"stride_grip_{i}") for i in s["stride_grip"]], **s["stride"])
    router = SlowOrStride(slow, StrideRetry(stride, **s["stride_retry"]), **s["slow_or_stride"])
    vx = deploy["twist_command"]["lin_vel_x"]
    outer = BrakeRamp(InputClip(router, **input_clip_ranges(deploy)), float(vx[0]), float(vx[1]), **s["brake_ramp"])
    bands = SpeedBands(outer, L("gallop"), **s["speed_bands"])
    return LatchedAccelerationClamp(bands, consts, 0.025).eval()


if __name__ == "__main__":
    print(__doc__)
