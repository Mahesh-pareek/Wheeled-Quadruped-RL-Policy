# Final architecture: H2p1r3 (stability tree + payload-trained sprint)

One TorchScript module, `final.pt`. It takes a float32 observation of shape (1, 360) and returns 16 actions per call,
one call every 20 ms. It loads with `torch.jit.load` alone; no project code is needed at run time.

In short, `final.pt` is PR #28's stability alternative (P5) with three changes:
1. Its sprint network is replaced by PR #35's sprint (rf2_s3 model 3996), fine-tuned for 1,102 PPO iterations on
   payloads of 0–10 kg (run `pl_p1`, model 5098).
2. The sprint gate is opened as in PR #35: confidence threshold 0.9 → 0 and recovery-confidence threshold 0.35 → 0.
3. The sprint weight rises at 0.02 instead of 0.05 per call, so it takes 1 s instead of 0.4 s.

Every block, every other network and `deploy.yaml` are PR #28's, byte for byte.

## Graph, in execution order

```text
final.pt   (input (1, 360) float32, output (1, 16), one call per 20 ms, batch 1)
└─ LatchedAccelerationClamp     horizon 0.025 s (20 ms hold + 5 ms action delay), cap 1.0
   └─ SpeedBands                lo_up 1.5, lo_dn 1.2, hi_up 6.5, hi_dn 6.0 m/s, decel 3.0 m/s², fade 0.2 s
      ├─ mid (1.5 ≤ s < 6.5):   gallop ............................ nets/gallop.pt
      └─ outer: BrakeRamp       decel 3.0 m/s², span 2.4, gate 2.5
         └─ InputClip           command ranges from deploy.yaml
            └─ SlowOrStride     sw_lo 2.0, sw_hi 2.5, fade 0.2 s, wheel_gain 2.0, decay 3.0, rev_min −0.5
               ├─ slow: SlowNet on_lo 1.4, on_hi 2.2, roll_k 0.7, hold_s 1.0, in_s 0.1, out_s 0.4
               │  ├─ calm ................................................ nets/slow_calm.pt
               │  └─ shove (while roll rate is high) ..................... nets/slow_shove.pt
               └─ fast: StrideRetry   warmup 0, retry 1.5 s
                  └─ StrideV3   threshold 0          ← H2 (P5: 0.9)
                                recovery_confidence_threshold 0   ← H2 (P5: 0.35)
                                sprint_rise 0.02     ← H2 (P5: 0.05)
                                recovery_min_speed 6.0, probe_after_s 3.0, release_s 1.0,
                                warmup 1.5 s, terrain 7.0 / 7.5, low_grip_cap 5.5, guards tilt 0.4 / rate 10.5 /
                                innovation 0.095 while sprinting (0.3 / 8.0 / 0.085 otherwise), recovery cap 3.0
                     ├─ base = PoseControl   scales 0.06 / 0.08 / 0.06, crouch_only
                     │  ├─ nominal = StopSelector
                     │  │   ├─ moving ...................................... actors/moving_control.pt
                     │  │   └─ stopping .................................... actors/stop_control.pt (copy 1)
                     │  └─ pose ............................................ nets/stride_pose.pt
                     ├─ robust = SpeedBlend(0.25)
                     │   ├─ controlled ..................................... actors/stop_control.pt (copy 2)
                     │   └─ faster ......................................... nets/stride_robust.pt
                     ├─ sprint ............................................. nets/stride_sprint.pt  ← payload10 pl_p1 m5098
                     ├─ recovery ........................................... nets/stride_recovery.pt
                     ├─ sprint confidence ×3 ............................... nets/stride_sprint_conf_{0,1,2}.pt
                     └─ grip ×3 ............................................ nets/stride_grip_{0,1,2}.pt
```

There are 16 network instances: 10 MLPs of 357,264 parameters and 6 classifiers of 16,769, so 3,673,254 parameters
in all. They come from 15 files; `stop_control.pt` is loaded twice, and each copy keeps its own state. Every network
runs on every call.

## What each part does

**Speed memory `s`** (inside SpeedBands): the newest forward command, but falling at no more than 3 m/s². Bands have
hysteresis:
- `s < 1.5` (1.2 on the way down) goes to the outer tree, whose SlowOrStride hands to the slow nets below 2.0–2.5 m/s;
- `1.5 ≤ s < 6.5` (6.0 on the way down) goes to the gallop;
- `s ≥ 6.5` goes to the outer tree, Stride side.

Band changes cross-fade over 0.2 s.

**BrakeRamp / InputClip**: the forward command seen by the outer tree falls at no more than 3 m/s². Commands are
clipped to the ranges in `deploy.yaml`.

**SlowNet**: blends the calm and shove nets by a gyro disturbance `d = max(|wz − wz_cmd|, 0.7·|wx|)` in rad/s.
- The shove weight is `smoothstep((d − 1.4)/(2.2 − 1.4))`.
- Once `d > 1.4` it holds for 1.0 s.
- It ramps in over 0.1 s and out over 0.4 s.

**StrideV3** (the high-speed arbiter, `policy/blocks.py`):
- *Sprint confidence*: the minimum of the three sprint classifiers, low-pass filtered (`0.96 / 0.04` per call).
  - With threshold 0, the filtered score is above the threshold from the first call. So the sprint becomes eligible
    1.5 s after reset (warm-up) once 25 calls have passed with no guard and no recovery hold.
  - The sprint weight then rises by 0.02 per call. It falls by 0.2 per call when the sprint is no longer eligible.
- *Blend*:
  - `fast = robust + f·(sprint − robust)`, with `f = smoothstep((v_cmd − 7.0)/0.5) · sprint_weight`;
  - `result = base + w·(fast − base)`, with `w = smoothstep((v_cmd − 7.0)/0.5) · pose_fraction`.
  - So below a 7 m/s command the base (StopSelector + pose) drives. From 7.5 m/s the sprint drives.
- *Guards* (computed from the observation history):
  - tilt = the norm of the gravity x/y components;
  - rate = the norm of the roll/pitch gyro;
  - innovation = how far gravity moved compared with the gyro's prediction.
  - Any of these over its limit arms a 3 s guard. While guarded, commands above 7 m/s are capped at 3 m/s and the
    recovery net takes over above 6 m/s.
  - Innovation above 0.10 marks "noisy" for 3 s: base command capped at 5.5 m/s, no fast blend.
- *Recovery by low confidence* is off, because the recovery-confidence threshold is 0. Its release path
  (`probe_after_s` 3, `release_s` 1) only fades out a low-confidence hold, never a guard, so it is inert in this
  model. Recovery here comes only from the guards, and ends when the guard's 3 s timer runs out.
- *Grip*: the minimum of the three grip classifiers, filtered. Below 0.6 it caps the robust net at 5.5 m/s.

**StopSelector**: `t = clamp(1 − |vx_cmd|/0.5, 0, 1)`, `w = t²(3 − 2t)`, output
`moving + w·(stopping − moving)`. The stop-trained actor drives at a zero command; the moving actor alone from
|vx| ≥ 0.5.

**SpeedBlend(0.25)**: `stop + 0.25·(robust − stop)`, an action blend, not averaged weights.

**LatchedAccelerationClamp** (outermost):
1. The inner tree sees its own last 6 raw actions in the `last_action` slot. Non-finite actions become 0.
2. Each leg target is held inside the torque window of the organisers' measured P50 motor curve:
   - hip/thigh driving side `max(0, min(38.71, 53.34 − 0.9759|w| − 0.04997w²))` N·m, zero above 24.3 rad/s;
   - knee `2·T(2|w|)`;
   - braking side flat at the plateau;
   - wheels on the simulator's law.
3. Latch: after the first command ≥ 6.5 m/s (until `reset()`), the window is also checked 25 ms ahead.
   - The forecast uses constant acceleration from 40 ms of joint-speed history.
   - The target must satisfy both the current and the future window.
   - If the two windows do not overlap, the current window wins.

## The sprint network

`nets/stride_sprint.pt` is PR #35's deploy wrapper with its actor MLP replaced (`policy/swap_sprint.py`).
- The wrapper is unchanged: command calibration, 6-frame history, observation and action permutation and sign for
  symmetry, scales and bias, and a heading integrator.
- The MLP is 372 → 512 → 256 → 128 → 16, ELU.
- Its weights are `actor_state_dict["mlp.*"]` of `final_weights.pt` (= `pl_p1/model_5098.pt`).

| Lineage step | Iterations | What changed |
|---|---|---|
| PR #14 selected sprint → … → rf2_s3 | 0 → 3996 | PR #35's sprint lineage (see `../RECONSTRUCTION_PROCEDURE.md`, part C1) |
| payload10 `pl_p1` link 1 | 3996 → 4300 | payloads 0–10 kg (`STRIDE_PAYLOAD_MAX=10`); every other knob as rf2_s3 |
| link 2 | 4300 → 4699 | same |
| link 3 | 4699 → 5098 | same → `final_weights.pt` |

## State and reset

Stateful parts:
- the clamp's action history and `fast_seen` latch;
- SpeedBands, BrakeRamp, SlowOrStride and SlowNet;
- StrideRetry's counters;
- StrideV3's sprint weight, scores, guard / noisy / recovery counters and release weight;
- every actor's heading filter and history.

`reset()` clears all of them. StrideV3 also resets itself when the observation history is backfilled, that is, when
all 6 frames are equal, as on the first call (`history_backfill_first_frame: true`). Call `reset()` at episode start
and then call `final.pt` once per 20 ms with batch 1.

## Deployment contract (`deploy.yaml`, byte-identical to PR #28's)

| Field | Value |
|---|---|
| policy step | 0.02 s (`deploy.yaml` declares `sim_dt 0.005 × decimation 4`) |
| observation | 6 frames × 60 values, `term_major_oldest_first`, backfilled on the first frame: velocity command (3), body angular velocity × 0.25 (3), projected gravity (3), joint position relative to default (16), joint velocity × 0.05 (16), last action (16), pose command (3) |
| action | 16 values in `action_joint_order` (FL, FR, RL, RR × hip, thigh, calf, wheel); raw clip ±100 |
| leg targets | `default + a × scale`, scales hip 0.125, thigh 0.25, calf 0.25; PD kp 40, kd 1.0 |
| wheel targets | velocity `a × 10` rad/s; kd 0.5 |
| default pose (thigh / calf) | front 0.65 / −1.44, rear 0.87 / −1.37528, hips 0 |
| command ranges | vx −1.0 … 8.5 m/s, vy ±0.5 m/s, wz ±1.0 rad/s |

The build reads only `twist_command` from `deploy.yaml`. Its other blocks are PR #28's descriptive metadata and are
not read by `final.pt`. In particular, `traction_gate` still lists PR #28's threshold 0.9,
recovery_confidence_threshold 0.35 and sprint_rise 0.05. This policy runs with 0, 0 and 0.02 (`policy/build.py`
`OVERRIDES`). The file is kept byte-identical so the evaluator contract is exactly the one P5 was evaluated under.

The sprint run's own `params/deploy.yaml` (in `training/runs/`) describes the sprint actor alone in training:
- 62-value frames including its heading feature;
- training-time delay and noise wrappers;
- 2.5 ms × 8 physics.

That is the wrapper's internal contract, not `final.pt`'s.

## Artefact hashes (sha256)

| File | sha256 |
|---|---|
| `final.pt` (shipped: the evaluated file with its `*.debug_pkl` members removed; same actions) | `465020ab779253f103a9cf4367041e657f4cf9697e255026bdf7b43e6483081e` |
| the evaluated file | `f8238a564ab0a72455a46f622bab3238c2af6402d606b635c9478f578887f4a1` |
| `final_weights.pt` (= `training/ckpts/pl_p1_model_5098.pt`) | `a6b34cb1d9436475c5b96f08b7008467120e2cc76eea2c0248a228cf11ae9bc6` |
| `deploy.yaml` | `f230fa8fa4c1ccf98a14efca31ac3cb682fdfbd1e680569513e2ac5be6dbe894` |
| `policy/templates/stride_sprint_rf2_s3.pt` (PR #35 `policy/nets/stride_sprint.pt`) | `264e69d372641af28c7121482dc28a08c0d80211313d814a8848261e76aa0343` |
| other networks, actors and policy code | `policy/SHA256SUMS` (all equal to PR #28 @ `ce57ef0`) |

## Verification (29 Nov)

| Check | Result |
|---|---|
| `python -I policy/build.py <out>` | 21 input hashes match; sprint MLP = `final_weights.pt` actor; 3,072 stateful steps, max action difference **0.0** against `final.pt` |
| `policy/swap_sprint.py` on rf2_s3 m3996 | reproduces PR #35's `stride_sprint.pt` weights exactly |
| timing (1 thread, Apple M-series, machine loaded by a parallel evaluation) | mean 5.5 ms, p50 4.4 ms. Same graph and network sizes as P5 (PR #28 alternative). No Raspberry Pi 4 timing yet |
| export | `torch.jit.script` only. ONNX opset 20 fails on `aten::searchsorted` / `prim::abs` (as every team candidate) |
