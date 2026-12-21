"""The decision tree of final.pt, assembled from the networks in nets/ and the blocks in blocks.py.

final.pt
└─ Clamp: torque backstop on the measured actuator curve, window widened by one plateau (cap 2.0), wheel speeds
   │      extrapolated 1.25 steps ahead, inner policy isolated ................. off: {"clamp_on": false}
 └─ RiseRamp: a rising forward command climbs at 2.5 m/s^2 to 3 m/s, holds 0.5 s, then goes straight on ... off: {"rise_ramp_on": false}
  └─ TiltFix: learned tilt estimate in place of the IMU filter's, blended in from 6.0 to 6.25 m/s ... nets/tilt_est.pt; off: {"tilt_fix_on": false}
   └─ GyroCal: standstill gyro-bias calibration, Mahony tilt correction (tilt_kp), wheel-odometry bias tracking below 3.05 m/s ... off: {"gyro_cal_on": false}
    └─ Unstick: hole escape (wheels stalled 2 s, body still -> back up 0.8 s, charge with nets/slow_shove_recovery_below_3_ms.pt) ... off: {"unstick_on": false}
     └─ HeadHold: no-leak heading + lateral hold on the turn command up to 6.125 m/s, released after a shove ... off: {"head_hold_on": false}
      └─ SpeedBands: gallop for 3.05-6.0 m/s (hand-back 2.8 / 5.5), outer elsewhere and for reverse / pose; turn in place on the gallop
         steep uphill (ground slope from body pitch + wheel positions): gallop from 12 deg with a forward command of at least
         4 m/s, body held parallel to the ramp while it climbs; not started on stairs ... off: {"speed_bands": {"slope_on_deg": 99}}
         heavy load (detected after 2 s of steady running at >= 4 m/s): brakes along a 2 m/s^2 ramp ... off: {"speed_bands": {"load_gate": false}}
       ├─ gallop slot = CmdSplit: one net at a time, hysteresis switch: recovery net from 4.75 up to 5.5 m/s, gallop from 5.75
       │  and below 4.25 and for 1.5 s after a brake (at once); 0.2 s cross-fade on other changes ... off: {"gallop_split_on": false}
       │  ├─ recovery ........................................... nets/gallop_recovery_4p75_to_5p5_ms.pt (gallop chain stage 19, gallop-band recovery)
       │  └─ gallop ............................................. nets/gallop_3_to_6p5_ms.pt
       └─ outer (the slow / high-speed branch, used outside the gallop band) = BrakeRamp (6 m/s^2, no span limit) > InputClip
          > SlowOrFast (slow nets below 3.05, FastMixer above 3.5, reverse < -0.5, pose)
          ├─ SlowNet
          │  ├─ calm .............................................. nets/slow_rolling_below_3_ms.pt  (rolling slow net to 4 m/s)
          │  └─ shove, only while the gyro reports a shove ......... nets/slow_shove_recovery_below_3_ms.pt (the same, trained under force shoves)
          └─ FastMixerRetry > FastMixer: high-speed experts, arbitrated with Stride v3's switching logic; only recovery and the
             grip classifiers are Stride v3's own nets, nominal / robust / sprint come from our gallop lineage
             ├─ base = nominal (below terrain_low, reverse, pose) .. nets/gallop_3_to_6p5_ms.pt (fast_nominal_net; weights shared)
             ├─ robust (terrain_low .. terrain_high and up) ........ nets/stride_robust_6_to_6p25_ms.pt (robust recipe from the gallop)  
             ├─ sprint (blended in from 7 to 7.5 m/s; gate off) .... nets/stride_sprint_above_6p25_ms.pt (gallop sprint, calf free)  
             ├─ recovery (above 6 m/s while the sprint guard trips) nets/stride_recovery.pt (Stride v3's recovery expert)
             ├─ (sprint confidence: Stride v3's gate classifiers; only read when a threshold is >= 0, not shipped)
             └─ grip (min of these; low grip caps robust's speed) .. nets/stride_grip_*.pt (Stride v3's)

Lazy ticks: a net whose output is not used this step (the gallop outside its band, the slow nets, the nominal net,
recovery, the escape net) only updates its heading filter (blocks.lazy: the filter update copied from the net's own
wrapper), so outputs are identical to running every net. A second load of the same file (the gallop in the nominal
slot, slow_shove in Unstick) shares the first one's weights. If a net is replaced or retrained with a different filter,
rerun final_policy/eqcheck.py (old vs new tree, max action difference must be 0).

SETTINGS holds every number the tree uses. A variant changes SETTINGS only.
"""
import json
from pathlib import Path
from typing import Dict

import torch
import yaml

from blocks import CmdMap, H, HipTuckOut, HipTuckAll
from blocks import (CmdSplit, BrakeRamp, Clamp, InputClip, SlowNet, SlowOrFast, SpeedBands, FastMixerRetry,
                    FastMixer, GyroCal, TiltFix, Unstick, RiseRamp, HeadHold, input_clip_ranges, lazy, StripTP, HandKick)

SETTINGS = {
    "slow_net": {"on_lo": 1.0, "on_hi": 1.8, "roll_k": 0.7, "hold_s": 1.0, "in_s": 0.1, "out_s": 0.4,
                 "idle_reset": False},   # True: shove latch held clear while the slow nets are unused (6 Dec braking dive)
    "fast_mixer": {"threshold": -1.0, "warmup_s": 1.5, "terrain_low": 6.0, "terrain_high": 6.25, "low_grip_cap": 5.5,
               "sprint_rise": 0.05, "sprint_guard_tilt": 0.4, "sprint_guard_rate": 10.5,
               "sprint_guard_innovation": 0.095, "recovery_forward_cap": 3.0, "recovery_min_speed": 6.0,
               "recovery_confidence_threshold": -1.0,   # -1: no confidence gate (recovery still blends in when the sprint guard trips)
               "sprint_from": 99.0,                     # 99: off (FastMixer blends nominal -> robust -> sprint from 7 to 7.5)
               "guard_sprint_w": 0.5, "guard_persist": 3, "guard_release_tilt": 0.2},   # tilt guard: sprint limits from sprint
               # weight 0.5, 3 consecutive ticks over a limit to trip, released below 0.2 rad (shipped before: 99 / 1 / -1 = off)
    "fast_sprint_conf": [],                # sprint-confidence classifiers (their minimum); only read when "threshold" or
                                         # "recovery_confidence_threshold" is >= 0, so none are loaded or shipped
    "fast_grip": [0, 1, 2],              # which grip classifiers are used (their minimum)
    "fast_retry": {"warmup": 75, "retry_s": 1.5},
    "slow_or_fast": {"sw_lo": 3.05, "sw_hi": 3.5, "fade_s": 0.2, "wheel_gain": 2.0, "decay": 3.0, "rev_min": -0.5},
    "brake_ramp": {"decel": 6.0, "span": 99.0, "gate": 2.5},   # version 3: decel 3.0, span 2.4 (one-step drop to cmd + 2.4)
    "speed_bands": {"lo_up": 3.05, "lo_dn": 2.8, "hi_up": 6.0, "hi_dn": 5.5, "decel": 3.0, "decel_hi": 2.0, "decel_split": 6.0, "fade_s": 0.2,
                    "turn_wz": 0.3, "turn_vx": 0.5, "turn_ki": 1.5, "turn_max": 1.5, "turn_hold_s": 0.3,   # turn in place on the gallop
                    # steep climbs: ground slope from body pitch + wheel positions; above 12 deg uphill for 0.5 s at band speeds
                    # below 3.05 m/s the gallop drives with a forward command of at least 4 m/s, and while it does the nets see
                    # gravity tilted by the slope above 6-10 deg (body parallel to the ramp). Stairs guard: no climb start within
                    # 2 s of a 4 cm riser, and within 10 s of one only while the wheels roll forward. slope_on_deg 99: off
                    "slope_on_deg": 12.0, "level_lo_deg": 6.0, "level_hi_deg": 10.0, "slope_cmd_min": 4.0, "level_vmax": 3.5,
                    "level_in_slope": True, "riser_cm": 4.0, "riser_hold_s": 2.0, "riser_mem_s": 10.0, "slope_wheel_min": 0.2,
                    # while the steep climb is on, forward commands above 5 m/s stay on the gallop capped at 5 (the
                    # sprint nets above 6.5 were never trained on ramps: 0.6 m/s up 20 deg at 8.5); 99: off
                    "slope_cmd_max": 5.0,
                    # version 6: a shove during a turn in place releases the turn latch (the slow nets' shove detector);
                    # for 0.5 s after the turn command reverses the detector ignores the yaw term. Band deceleration 3 m/s^2
                    # (version 5: 2): the forward command the gallop sees falls at most this fast while it hands back
                    "shove_turn_release": True, "sh_rev_ignore_s": 0.5,
                    # heavy-load gate: after 2 s at a constant forward command >= 4 m/s, a fixed detector on joint, gravity and
                    # pitch-rate statistics flags a heavy load (latched until reset). Flagged, the band speed falls at load_decel at
                    # every speed and the gallop slot brakes along it instead of seeing the raw step to the new command
                    "load_gate": True, "load_decel": 2.0, "load_outer": True, "load_outer_below": 3.05,
                    "load_wheel_margin": 1.0,
                    # second detector (v2: 1.5 s window, constants fitted on this tree's own inputs, file next to tree.py) from
                    # 5 m/s up; either detector latches the flag (below 5 m/s only the 2 s detector runs)
                    "load_spec2": "loadgate_v2_w75.json", "load_min_cmd2": 5.0},
    "outer_vx_max": None,                # optional forward-command cap of the outer path (None: the deploy range)
    "fast_nominal_net": "gallop_3_to_6p5_ms",        # the net in FastMixer's nominal slot (Stride v3's own control actor is not shipped)
    "unstick_on": True,                  # False: no hole escape (version 3)
    "unstick": {"stuck_s": 2.0, "calm_w": 0.5},
    "tilt_fix_on": True,                 # False: the policy sees the IMU filter's tilt directly (version 4)
    "tilt_fix": {"gate_lo": 6.0, "gate_hi": 6.25},   # forward-command band over which the estimate replaces the filter's tilt
    "gyro_cal_on": True,                 # False: no gyro-bias calibration (version 4)
    "gyro_cal": {"tau_s": 1.0, "still_jv": 0.5, "still_w": 0.3, "cmd_eps": 0.05, "odo_k": 0.0678, "odo_tau": 3.0,
                 "tilt_kp": 0.5},
    "rise_ramp_on": True,                # speed-up ramp on the forward command (slow net to 3 m/s first)
    "rise_ramp": {"rate_lo": 2.5, "hold_v": 3.0, "hold_s": 0.5, "rate_hi": 99.0},   # 99: no ramp above hold_v
    "head_hold_on": True,                # outer heading + lateral hold (HeadHold) around SpeedBands, inside Unstick
    "head_hold": {"v_on": 0.5, "k_psi": 3.0, "k_y": 0.12, "u_max": 0.8, "euler_hi": 0.0, "hi_scale": 0.0, "hi_v": 6.125,
                  "slip_v": [4.0, 5.0, 6.0, 7.0], "slip_deg": [0.0, -0.4, -1.1, -2.4],   # sideslip compensation
                  "dist_on": True},  # released for a while after a shove / large roll / unexpected yaw rate
    # 5 Dec trot/gallop build: the gallop slot's two nets and an optional forward-command map on the low one.
    # Defaults reproduce version 9 (recovery net low, gallop high, no map).
    "mid_lo_net": "gallop_recovery_4p75_to_5p5_ms", "mid_hi_net": "gallop_3_to_6p5_ms", "mid_lo_map": None,
    # 6 Dec: gallop-slot nets ("lo" / "hi") kept as baseline only (blocks.StripTP: Stride's robust / sprint / recovery experts and
    # classifiers dropped; they get weight 0 below a 7 m/s command). Default off = version 9 / the 5 Dec builds.
    "mid_strip": [],
    # 6 Dec: hand-over kick on the low gallop-slot net (blocks.HandKick): {"v": 3.2, "s": 0.5, "cmin": 2.6}; {} = off
    "mid_lo_kick": {},
    # 5 Dec user: "replace the slownet with the trot net completely": nets for SlowNet's calm / shove slots and Unstick's escape
    # slot, and per-net forward-command maps (net name -> [[x, y], ...], applied wherever that net is loaded through LM)
    "slow_calm_net": "slow_rolling_below_3_ms", "slow_shove_net": "slow_shove_recovery_below_3_ms",
    "unstick_net": "slow_shove_recovery_below_3_ms", "net_maps": {}, "net_hiptuck": {},
    "gallop_split_on": True,             # version 6: nets/gallop_recovery_4p75_to_5p5_ms.pt drives the gallop band up to c_lo, nets/gallop_3_to_6p5_ms.pt from c_hi
    "gallop_split": {"switch": True, "c_lo": 5.5, "c_hi": 5.75, "g_lo": 4.25, "g_hi": 4.75, "fade_s": 0.2,
                     "brake_drop": 1.0, "brake_hold_s": 1.5, "brake_instant": True},
    "clamp_on": True,                    # wrap the tree in Clamp
    "clamp": {"cap": 2.0, "wheel_cap": 1.0, "predict": 1.25},
}


# Names before 3 Dec (renamed because the high-speed branch is mostly our own gallop-lineage nets, not Stride v3's):
# old variant keys and net names keep working.
OLD_KEYS = {"stride": "fast_mixer", "stride_sprint_conf": "fast_sprint_conf", "stride_grip": "fast_grip",
            "stride_retry": "fast_retry", "slow_or_stride": "slow_or_fast", "stride_nominal_net": "fast_nominal_net"}
OLD_NETS = {"stride_robust": "fast_robust", "stride_sprint": "fast_sprint", "stride_recovery": "fast_recovery",
            "stride_grip_0": "grip_classifier_0", "stride_grip_1": "grip_classifier_1", "stride_grip_2": "grip_classifier_2",
            "gallop_lo": "gallop_recovery"}


def merged(over: Dict) -> Dict:
    s = json.loads(json.dumps(SETTINGS))
    for k, v in (over or {}).items():
        k = OLD_KEYS.get(k, k)
        if isinstance(v, dict):
            s[k].update(v)
        else:
            s[k] = v
    return s


# Version 10 layout (final_policy/trot_gallop.json): the trot network below 6 m/s, the gallop network from 6 m/s, and the
# hand-up and start-ramp settings that go with them. With that file emptied to {} the tree is version 9 again.
SETTINGS = merged(json.load(open(Path(__file__).with_name("trot_gallop.json"))))


def build(nets: Path, deploy: Dict, consts: Dict, over: Dict = None) -> torch.nn.Module:
    s = merged(over)
    first = {}

    def L(name: str):
        """Load a net. A second load of the same file gets its own filter state but shares the first one's weights
        (the parameters point at the same storage, so final.pt stores them once)."""
        if not (nets / f"{name}.pt").exists():   # a name from before the 3 Dec rename, when that file is not here
            name = OLD_NETS.get(name, name)
        m = torch.jit.load(str(nets / f"{name}.pt"), map_location="cpu")
        if name in first:
            with torch.no_grad():
                for (_, p), (_, q) in zip(m.named_parameters(), first[name].named_parameters()):
                    assert p.shape == q.shape and torch.equal(p, q)
                    p.set_(q)
        else:
            first[name] = m
        return m

    if (s["fast_mixer"]["threshold"] >= 0 or s["fast_mixer"]["recovery_confidence_threshold"] >= 0) and not s["fast_sprint_conf"]:
        raise ValueError("a sprint-confidence threshold >= 0 needs the sprint-confidence classifiers (\"fast_sprint_conf\")")
    def LM(name: str):
        m = lazy(L(name))
        km = s["net_maps"].get(name)
        if km:
            m = CmdMap(m, [float(k[0]) for k in km], [float(k[1]) for k in km])
        return m

    slow = SlowNet(LM(s["slow_calm_net"]), LM(s["slow_shove_net"]), **s["slow_net"])
    base = lazy(L(s["fast_nominal_net"]))
    fast = FastMixer(base, lazy(L("stride_robust_6_to_6p25_ms")), lazy(L("stride_sprint_above_6p25_ms")), lazy(L("stride_recovery")),
                     [L(f"fast_sprint_conf_{i}") for i in s["fast_sprint_conf"]],
                     [L(f"stride_grip_{i}") for i in s["fast_grip"]], **s["fast_mixer"])
    router = SlowOrFast(slow, FastMixerRetry(fast, **s["fast_retry"]), **s["slow_or_fast"])
    vx = deploy["twist_command"]["lin_vel_x"]
    icr = input_clip_ranges(deploy)
    vx_hi = float(vx[1])
    if s.get("outer_vx_max") is not None:   # forward command cap of the outer path (deploy.yaml's range is unchanged)
        vx_hi = min(vx_hi, float(s["outer_vx_max"]))
        icr["hi"][icr["c0"]:icr["c0"] + 3 * H:3] = torch.clamp(icr["hi"][icr["c0"]:icr["c0"] + 3 * H:3], max=vx_hi)
    outer = BrakeRamp(InputClip(router, **icr), float(vx[0]), vx_hi, **s["brake_ramp"])
    strip = s.get("mid_strip", [])
    mid = StripTP(L(s["mid_hi_net"])) if "hi" in strip else lazy(L(s["mid_hi_net"]))
    tk = s.get("net_hiptuck", {}).get(s["mid_hi_net"])
    if tk is not None:   # hip tuck-in clamp for a net trained under GATE_HIP_TUCK_MAX (target <= tk rad inward)
        order = deploy["action_joint_order"]; sc = {}
        for a in deploy["actions"].values():
            for j, v in zip(a["joint_names"], a["scale"]):
                sc[j] = float(v)
        lo, hi = [-1e9] * len(order), [1e9] * len(order)
        for l in ("FL", "FR", "RL", "RR"):
            j = f"{l}_hip_joint"; i = order.index(j)
            if l[1] == "L": lo[i] = -float(tk) / sc[j]
            else: hi[i] = float(tk) / sc[j]
        mid = HipTuckOut(mid, lo, hi)
    if s["gallop_split_on"]:
        lo = StripTP(L(s["mid_lo_net"])) if "lo" in strip else lazy(L(s["mid_lo_net"]))
        if s["mid_lo_map"]:
            lo = CmdMap(lo, [float(k[0]) for k in s["mid_lo_map"]], [float(k[1]) for k in s["mid_lo_map"]])
        if s.get("mid_lo_kick"):
            lo = HandKick(lo, **s["mid_lo_kick"])
        mid = CmdSplit(lo, mid, **s["gallop_split"])
    sb = dict(s["speed_bands"])
    for key in ("load_spec", "load_spec2"):
        if sb.get(key) and not Path(sb[key]).is_absolute():
            sb[key] = str(Path(__file__).resolve().parent / sb[key])
    bands = SpeedBands(outer, mid, **sb)
    if s.get("hip_tuck_all") is not None:   # 6 Dec arena loop: hip tuck-in clamp on every net's output (off when absent)
        order = deploy["action_joint_order"]; sc = {}
        for a in deploy["actions"].values():
            for j, v in zip(a["joint_names"], a["scale"]):
                sc[j] = float(v)
        lo, hi = [-1e9] * len(order), [1e9] * len(order)
        for l in ("FL", "FR", "RL", "RR"):
            j = f"{l}_hip_joint"; i = order.index(j)
            if l[1] == "L": lo[i] = -float(s["hip_tuck_all"]) / sc[j]
            else: hi[i] = float(s["hip_tuck_all"]) / sc[j]
        bands = HipTuckAll(bands, lo, hi)
    if s["head_hold_on"]:   # inside Unstick: its back-up command resets the hold, and its escape net is never steered
        bands = HeadHold(bands, **s["head_hold"])
    if s["unstick_on"]:
        bands = Unstick(bands, LM(s["unstick_net"]), **s["unstick"])
    if s["gyro_cal_on"]:
        gc = dict(s["gyro_cal"])
        if s["tilt_fix_on"]:   # no Mahony tilt correction where TiltFix's learned estimate replaces the filter's tilt
            gc.setdefault("tilt_off_lo", float(s["tilt_fix"]["gate_lo"])); gc.setdefault("tilt_off_hi", float(s["tilt_fix"]["gate_hi"]))
        bands = GyroCal(bands, **gc)
    if s["tilt_fix_on"]:
        bands = TiltFix(bands, L("tilt_est"), **s["tilt_fix"])
    if s["rise_ramp_on"]:
        bands = RiseRamp(bands, float(vx[0]), float(vx[1]), **s["rise_ramp"])
    if not s["clamp_on"]:
        return bands.eval()
    return Clamp(bands, consts, **s["clamp"]).eval()


if __name__ == "__main__":
    print(__doc__)
