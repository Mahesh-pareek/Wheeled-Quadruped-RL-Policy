"""The decision tree of final.pt, assembled from the networks in nets/ and the blocks in blocks.py.

final.pt
└─ CommandRamp (forward command <= 3 m/s^2 when slowing, 5 m/s^2 when speeding up)
   └─ InputClip (every input to its deploy range)
      └─ SlowOrStride: slow net below 2.0 m/s, Stride above 2.5 m/s, reverse < -0.5, pose
         ├─ slow net ........................................... nets/slow.pt            (spikepush600)
         └─ StrideRetry > StrideV3
            ├─ base = PoseControl
            │  ├─ nominal (below terrain_low, reverse) ......... nets/stride_nominal.pt  (riskfix rf4_b6 m1996)
            │  └─ pose (crouch / pitch / roll commands) ........ nets/stride_pose.pt
            ├─ robust (terrain_low .. terrain_high and up) ..... nets/stride_robust.pt
            ├─ sprint (7-7.5 m/s and up, gate open) ............ nets/stride_sprint.pt   (riskfix rf2_s3 m3996)
            ├─ recovery (above 7 m/s after a tilt / gyro spike)  nets/stride_recovery.pt
            ├─ sprint confidence (min of these; gate open) ..... nets/stride_sprint_conf_*.pt
            └─ grip (min of these; low grip caps robust's speed) nets/stride_grip_*.pt

SETTINGS holds every number the tree uses. A variant changes SETTINGS only. The two "gate open" numbers are PR #27's:
threshold 0 lets the sprint in whatever the sprint classifiers say, and recovery_confidence_threshold 0 stops a low
classifier score from forcing recovery (PR #17's classifiers switch the sprint off under realistic sensing).
"""
from pathlib import Path
from typing import Dict
import json

import torch

from blocks import CommandRamp, InputClip, PoseControl, SlowOrStride, StrideRetry, StrideV3, input_clip_ranges

SETTINGS = {
    "pose_control": {"scales": [0.06, 0.08, 0.06], "crouch_only": True},
    "stride": {"threshold": 0.0, "warmup_s": 1.5, "terrain_low": 7.0, "terrain_high": 7.5, "low_grip_cap": 5.5,
               "sprint_rise": 0.05, "sprint_guard_tilt": 0.4, "sprint_guard_rate": 10.5,
               "sprint_guard_innovation": 0.095, "recovery_forward_cap": 3.0, "recovery_min_speed": 7.0,
               "recovery_confidence_threshold": 0.0},
    "stride_retry": {"warmup": 75, "retry_s": 1.5},
    "slow_or_stride": {"sw_lo": 2.0, "sw_hi": 2.5, "fade_s": 0.2, "wheel_gain": 2.0, "decay": 3.0, "rev_min": -0.5},
    "command_ramp": {"step_up": 0.1, "step_max": 0.06},
}


def merged(over: Dict) -> Dict:
    s = json.loads(json.dumps(SETTINGS))
    for k, v in (over or {}).items():
        if isinstance(v, dict):
            s[k].update(v)
        else:
            s[k] = v
    return s


def build(nets: Path, deploy: Dict, over: Dict = None) -> torch.nn.Module:
    s = merged(over)
    L = lambda name: torch.jit.load(str(nets / f"{name}.pt"), map_location="cpu")
    base = PoseControl(L("stride_nominal"), L("stride_pose"), **s["pose_control"])
    stride = StrideV3(base, L("stride_robust"), L("stride_sprint"), L("stride_recovery"),
                      [L(f"stride_sprint_conf_{i}") for i in range(3)], [L(f"stride_grip_{i}") for i in range(3)],
                      **s["stride"])
    router = SlowOrStride(L("slow"), StrideRetry(stride, **s["stride_retry"]), **s["slow_or_stride"])
    return CommandRamp(InputClip(router, **input_clip_ranges(deploy)), **s["command_ramp"]).eval()


if __name__ == "__main__":
    print(__doc__)
