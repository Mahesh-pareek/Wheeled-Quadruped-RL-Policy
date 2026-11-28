# Exact final architecture: PR #35 (omniswitch v1)

Verified 29 Nov from `tree/policy/tree.py`, `tree/policy/blocks.py` and `tree/submission/deploy.yaml` @ `f9b2a87`.
`final.pt` rebuilds with action difference 0 over 3,072 stateful steps (see `../source/RECONSTRUCTION_PROCEDURE.md`).

## Graph, in execution order

```text
final.pt   (TorchScript, input float32 (1, 360), output 16 actions, one call per 20 ms)
└─ CommandRamp  step_up 0.1, step_max 0.06
   └─ InputClip  every input to its deploy range
      └─ StandCalib  vy / wz knots, v_full 0.2, v_off 0.5
         └─ SlowOrStride  sw_lo 2.0, sw_hi 2.5, fade 0.2 s, wheel_gain 2.0, decay 3.0, rev_min −0.5
            ├─ slow side: OmniSwitch  v_stand 0.3, on 0.05, fade 0.2 s
            │  ├─ base ... nets/slow.pt        spikepush600
            │  └─ omni ... nets/slow_omni.pt   it23 c model 2499
            └─ fast side: StrideRetry  warmup 75 ticks, retry 1.5 s
               └─ StrideV3  threshold 0, warmup 1.5 s, terrain_low 7.0, terrain_high 7.5, low_grip_cap 5.5,
                            sprint_rise 0.05, guards tilt 0.4 / rate 10.5 / innovation 0.095,
                            recovery_forward_cap 3.0, recovery_min_speed 7.0, recovery_confidence_threshold 0
                  ├─ base = PoseControl  scales 0.06 / 0.08 / 0.06, crouch_only
                  │  ├─ nominal ... nets/stride_nominal.pt   rf4_b6 model 1996 (below 7 m/s, reverse)
                  │  └─ pose ...... nets/stride_pose.pt      Stride v3 (crouch / pitch / roll commands)
                  ├─ robust ....... nets/stride_robust.pt    Stride v3 (7.0–7.5 m/s and up)
                  ├─ sprint ....... nets/stride_sprint.pt    rf2_s3 model 3996 (7.5 m/s and up)
                  ├─ recovery ..... nets/stride_recovery.pt  Stride v3 (above 7 m/s after a tilt / gyro spike)
                  ├─ sprint confidence ×3 .. nets/stride_sprint_conf_{0,1,2}.pt   (no effect: see below)
                  └─ grip ×3 ............... nets/stride_grip_{0,1,2}.pt   (minimum caps robust at 5.5 m/s on low grip)
```

No torque clamp and no hip clamp. 13 networks, 2,601,462 parameters.

## The switching blocks added by #35

**OmniSwitch** (inside the slow side, so only below the 2.0 / 2.5 m/s SlowOrStride switch).
- Reads the newest command frame. Target weight 1 when `|vx| < 0.3` and `max(|vy|, |wz|) > 0.05`; otherwise 0.
- Weight `w` moves towards the target by at most `0.02 / 0.2 = 0.1` per call (0.2 s crossfade either way).
- Output `(1 − w)·base + w·omni`. At `w = 0` it returns base's output exactly.
- Both nets run every call, so their internal heading filters stay current.
- State: buffer `w`. `reset()` zeroes it and resets both nets.

**StandCalib** (outside the router, on all six command frames).
- Maps vy and wz through odd, piecewise-linear knots (wanted response → command that gives it), measured on
  `slow_omni.pt` standing still in this tree, flat, realistic sensing:
  - vy: (0, 0), (0.05, 0.55), (0.38, 0.6), (0.79, 0.8), (1.10, 1.0), (1.27, 1.2)
  - wz: (0, 0), (0.20, 0.5), (0.28, 0.6), (0.51, 0.75), (0.87, 1.0), (1.15, 1.25), (1.42, 1.5)
- Blend `g = clamp((0.5 − |vx|) / 0.3, 0, 1)`: the full map at `|vx| ≤ 0.2`, identity from `|vx| ≥ 0.5`.
- Stateless. No grass, marble or payload data behind the knots.

**Unchanged path.** With `{"omni_switch": {"v_stand": -1}, "stand_calib": {"v_full": -2, "v_off": -1}}` the tree equals
PR #31's `final.pt` (`72c60b2`) with action difference 0. All moving behaviour is PR #31's.

## Other blocks

- **CommandRamp** (vx only): rises by at most 0.1 per tick (5 m/s²) while |vx| grows in the same direction. Falls by at
  most 0.06 per tick (3 m/s²) when |vx| shrinks or the sign flips. Seen vx starts at 0 at episode start. vy and wz are
  not ramped.
- **SlowOrStride**: speed memory = max(command, decaying memory), held up by the wheel speed. Stride at ≥ 2.5, slow at
  ≤ 2.0, 0.2 s crossfade. Reverse below −0.5 and any pose command force Stride.
- **StrideV3 sprint gate is open.** The three sprint-confidence classifiers feed only `sprint_score`. It ends in a
  sigmoid, so it is always > 0; with both thresholds at 0 it decides nothing. Replacing them with a constant 1 gives
  action difference 0.0 (author's check, 29 Nov).

## State and reset

- Stateful: ramp output, StandCalib none, SlowOrStride memory and fade, OmniSwitch `w`, StrideRetry counters,
  StrideV3 sprint weight, guards, recovery hold, filtered classifier scores, and each net's heading filters.
- Call `reset()` at episode start. A fully backfilled observation history also resets the blocks.
- Call exactly once per 20 ms, in order. Batch size 1.

## Deployment contract (`submission/deploy.yaml`)

| Field | Value |
|---|---|
| policy_dt | 0.02 s |
| declared sim_dt × decimation | 0.005 × 4 (inherited from PR #17; see the procedure, part 0) |
| observation | 6 frames × 60, `term_major_oldest_first`, 360 values |
| commands | vx −1.0…8.5, vy ±0.5, wz ±1.0 m/s, rad/s |
| default pose (thigh / calf) | front 0.65 / −1.44, rear 0.87 / −1.37528 |
| leg PD | kp 40, kd 1.0; wheels kd 0.5 (velocity) |
| actuator | DC motor; saturation 40 / 40 / 80 N·m; velocity limit 19.03 / 19.03 / 9.52 rad/s |

## Artefact hashes (sha256)

| File | sha256 |
|---|---|
| `submission/final.pt` | `a8a54e86fb3304647a956754981ec0bd7e2faefedbf94f691e0a777429d0d81b` |
| `submission/final_weights.pt` | `eecb3f6ec98711169744d8a018d9032aa5480c59d7d62487247546f64991bdfc` |
| `submission/deploy.yaml` | `781503eddd0275295f7db434de8a562f8dda063344b6dcac7e4214ebb501d131` |
| `nets/slow.pt` | `56c4a4c7c66421c527ee529471552180a83a52ddf2f2286f0a32338811749c6e` |
| `nets/slow_omni.pt` | `940b7907cc2e4e125102c83ec6c0eb046f9b5cda14e9fc4e82d799b880e32f0b` |
| `nets/stride_nominal.pt` | `6b00d4dfe05709069116a99e7d5f85f5cae7c5b2f6982cb39d8e9416dee00d0a` |
| `nets/stride_pose.pt` | `9910bc68dbf02ec64f478ba4d04deb38e554cd449eaecba424c4910ab88905ce` |
| `nets/stride_robust.pt` | `369f25106affc36b5266a67eee43bf72a6b18325cfe2ebc340853d389d64ce73` |
| `nets/stride_sprint.pt` | `264e69d372641af28c7121482dc28a08c0d80211313d814a8848261e76aa0343` |
| `nets/stride_recovery.pt` | `eed66facf93cfcb80a18db14196848040ab7d78b63fc40e0536ac75507be3abc` |
| `nets/stride_sprint_conf_0/1/2.pt` | `8c475ad6…`, `060ebe85…`, `f93e5345…` |
| `nets/stride_grip_0/1/2.pt` | `db9ddf52…`, `d009cbe2…`, `865254bf…` |

## Build verification (29 Nov)

| Check | Result |
|---|---|
| `build.py --check submission/final.pt` | 0 over 3,072 stateful steps |
| switch off vs PR #31 `final.pt` | 0 |
| switch on vs PR #31 `final.pt` | 2.83 (standing vy / wz segments only) |
| sprint-confidence nets → constant 1 | 0.0 (author) |
| laptop timing | 1.10 ms per call, Mac, 1 thread (author). Not timed on a Raspberry Pi 4B |
| export | `torch.jit.script` only; no trace or ONNX parity |
