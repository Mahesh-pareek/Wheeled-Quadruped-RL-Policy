"""The decision tree of final.pt, assembled from the networks in nets/ and the blocks in blocks.py.

final.pt
└─ TiltFix: learned tilt estimate in place of the IMU filter's, blended in from 7 to 7.5 m/s ... nets/tilt_est.pt; off: {"tilt_fix_on": false}
 └─ GyroCal: standstill gyro-bias calibration (bias averaged while standing, subtracted from the gyro) ... off: {"gyro_cal_on": false}
  └─ Unstick: hole escape (wheels stalled 2 s, body still -> back up 0.8 s, charge with nets/slow_shove.pt) ... off: {"unstick_on": false}
   └─ SpeedBands: gallop for 2.5-6.5 m/s (hand-back 2.2 / 6.0), outer elsewhere and for reverse / pose
    ├─ gallop ................................................ nets/gallop.pt (sideways-tracking gallop)
    └─ outer = BrakeRamp (6 m/s^2, no span limit) > InputClip > SlowOrStride (slow below 2.5, Stride above 3.0, reverse < -0.5, pose)
       ├─ SlowNet
       │  ├─ calm .............................................. nets/slow_calm.pt  (rolling slow net, hips tucked less)
       │  └─ shove, only while the gyro reports a shove ......... nets/slow_shove.pt (hh400)
       └─ StrideRetry > StrideV3
          ├─ base = PoseControl
          │  ├─ nominal (below terrain_low, reverse) ............ nets/gallop.pt (stride_nominal_net)
          │  └─ pose (crouch / pitch / roll commands) ........... nets/stride_pose.pt
          ├─ robust (terrain_low .. terrain_high and up) ........ nets/stride_robust.pt (robust recipe from the gallop)
          ├─ sprint (blended in from 7 to 7.5 m/s; gate off) .... nets/stride_sprint.pt (gallop sprint, calf free)
          ├─ recovery (off: recovery_confidence_threshold -1) ... nets/stride_recovery.pt
          ├─ sprint confidence (min of these; unused, gate off) . nets/stride_sprint_conf_*.pt
          └─ grip (min of these; low grip caps robust's speed) .. nets/stride_grip_*.pt

No torque clamp by default ("clamp_on": False): the networks' targets go to the actuators unchanged. With
{"clamp_on": true} the tree is wrapped in Clamp (measured actuator curve, braking side mirrored, wheels at
wheel_cap x the simulator's law; inner policy isolated).

SETTINGS holds every number the tree uses. A variant changes SETTINGS only.
"""
import json
from pathlib import Path
from typing import Dict

import torch
import yaml

from blocks import (BrakeRamp, Clamp, InputClip, PoseControl, SlowNet, SlowOrStride, SpeedBands, StrideRetry,
                    StrideV3, GyroCal, TiltFix, Unstick, input_clip_ranges)

SETTINGS = {
    "slow_net": {"on_lo": 1.4, "on_hi": 2.2, "roll_k": 0.7, "hold_s": 1.0, "in_s": 0.1, "out_s": 0.4},
    "pose_control": {"scales": [0.06, 0.08, 0.06], "crouch_only": True},
    "stride": {"threshold": -1.0, "warmup_s": 1.5, "terrain_low": 7.0, "terrain_high": 7.5, "low_grip_cap": 5.5,
               "sprint_rise": 0.05, "sprint_guard_tilt": 0.4, "sprint_guard_rate": 10.5,
               "sprint_guard_innovation": 0.095, "recovery_forward_cap": 3.0, "recovery_min_speed": 7.0,
               "recovery_confidence_threshold": -1.0,   # -1: sprint gate and recovery off
               "sprint_from": 99.0},                    # 99: off (Stride blends nominal -> robust -> sprint from 7 to 7.5)
    "stride_sprint_conf": [0, 1, 2],     # which sprint-confidence classifiers are used (their minimum)
    "stride_grip": [0, 1, 2],            # which grip classifiers are used (their minimum)
    "stride_retry": {"warmup": 75, "retry_s": 1.5},
    "slow_or_stride": {"sw_lo": 2.5, "sw_hi": 3.0, "fade_s": 0.2, "wheel_gain": 2.0, "decay": 3.0, "rev_min": -0.5},
    "brake_ramp": {"decel": 6.0, "span": 99.0, "gate": 2.5},   # version 3: decel 3.0, span 2.4 (one-step drop to cmd + 2.4)
    "speed_bands": {"lo_up": 2.5, "lo_dn": 2.2, "hi_up": 6.5, "hi_dn": 6.0, "decel": 3.0, "fade_s": 0.2},
    "stride_nominal_net": "gallop",      # the net in Stride's nominal slot ("stride_nominal" = Stride v2's control actor)
    "unstick_on": True,                  # False: no hole escape (version 3)
    "unstick": {"stuck_s": 2.0, "calm_w": 0.5},
    "tilt_fix_on": True,                 # False: the policy sees the IMU filter's tilt directly (version 4)
    "tilt_fix": {"gate_lo": 7.0, "gate_hi": 7.5},   # forward-command band over which the estimate replaces the filter's tilt
    "gyro_cal_on": True,                 # False: no gyro-bias calibration (version 4)
    "gyro_cal": {"tau_s": 1.0, "still_jv": 0.5, "still_w": 0.3, "cmd_eps": 0.05},
    "clamp_on": False,                   # True: wrap the tree in Clamp
    "clamp": {"cap": 1.0, "wheel_cap": 0.9},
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
    s = merged(over)
    L = lambda name: torch.jit.load(str(nets / f"{name}.pt"), map_location="cpu")
    slow = SlowNet(L("slow_calm"), L("slow_shove"), **s["slow_net"])
    base = PoseControl(L(s["stride_nominal_net"]), L("stride_pose"), **s["pose_control"])
    stride = StrideV3(base, L("stride_robust"), L("stride_sprint"), L("stride_recovery"),
                      [L(f"stride_sprint_conf_{i}") for i in s["stride_sprint_conf"]],
                      [L(f"stride_grip_{i}") for i in s["stride_grip"]], **s["stride"])
    router = SlowOrStride(slow, StrideRetry(stride, **s["stride_retry"]), **s["slow_or_stride"])
    vx = deploy["twist_command"]["lin_vel_x"]
    outer = BrakeRamp(InputClip(router, **input_clip_ranges(deploy)), float(vx[0]), float(vx[1]), **s["brake_ramp"])
    bands = SpeedBands(outer, L("gallop"), **s["speed_bands"])
    if s["unstick_on"]:
        bands = Unstick(bands, L("slow_shove"), **s["unstick"])
    if s["gyro_cal_on"]:
        bands = GyroCal(bands, **s["gyro_cal"])
    if s["tilt_fix_on"]:
        bands = TiltFix(bands, L("tilt_est"), **s["tilt_fix"])
    if not s["clamp_on"]:
        return bands.eval()
    return Clamp(bands, consts, **s["clamp"]).eval()


if __name__ == "__main__":
    print(__doc__)
