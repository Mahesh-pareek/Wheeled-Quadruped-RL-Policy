# Exact final architecture: PR #28 optional stability alternative (`stride_stability_v1`)

Verified 29 Nov from `tree/policy/alternatives/stride_stability_v1/02_source/{tree,blocks,stop_selector,speed_blend,latched_acceleration_clamp}.py`
@ `ce57ef0`. The rebuild matches `01_policy/final.pt` with action difference 0.0 over 3,072 stateful steps (see
`../source/RECONSTRUCTION_PROCEDURE.md`).

## Graph, in execution order

```text
01_policy/final.pt   (TorchScript, input float32 (1, 360), output 16 actions, one call per 20 ms)
└─ LatchedAccelerationClamp  horizon 0.025 s (20 ms hold + 5 ms action delay), cap 1.0
   └─ SpeedBands  lo_up 1.5, lo_dn 1.2, hi_up 6.5, hi_dn 6.0, decel 3.0, fade 0.2 s
      ├─ mid: gallop ......................................... nets/gallop.pt (stage 14 model_1200, default's)
      └─ outer: BrakeRamp  decel 3.0, span 2.4, gate 2.5
         └─ InputClip
            └─ SlowOrStride  sw_lo 2.0, sw_hi 2.5, fade 0.2 s, wheel_gain 2.0, decay 3.0, rev_min −0.5
               ├─ slow side: SlowNet  on_lo 1.4, on_hi 2.2, roll_k 0.7, hold_s 1.0, in_s 0.1, out_s 0.4
               │  ├─ calm .... nets/slow_calm.pt   (spikepush600)
               │  └─ shove ... nets/slow_shove.pt  (hh400)
               └─ fast side: StrideRetry  warmup 0, retry 1.5 s                                    ← changed (default 75)
                  └─ StrideV3  threshold 0.9, recovery_confidence_threshold 0.35, recovery_min_speed 6.0 ← changed (7.0)
                               probe_after_s 3.0, release_s 1.0                                     ← new
                               warmup 1.5 s, terrain 7.0 / 7.5, low_grip_cap 5.5, guards as default
                     ├─ base = PoseControl  scales 0.06 / 0.08 / 0.06, crouch_only
                     │  ├─ nominal = StopSelector                                                  ← new
                     │  │   ├─ moving ... 02_source/actors/moving_control.pt
                     │  │   └─ stopping . 02_source/actors/stop_control.pt  (copy 1)
                     │  └─ pose ......... nets/stride_pose.pt
                     ├─ robust = SpeedBlend(0.25)                                                   ← new
                     │   ├─ controlled .. 02_source/actors/stop_control.pt  (copy 2, own state)
                     │   └─ faster ...... nets/stride_robust.pt
                     ├─ sprint .......... nets/stride_sprint.pt     (Stride v3, confidence-gated)
                     ├─ recovery ........ nets/stride_recovery.pt
                     ├─ sprint confidence ×3 .. nets/stride_sprint_conf_{0,1,2}.pt  (gate in use: threshold 0.9)
                     └─ grip ×3 ............... nets/stride_grip_{0,1,2}.pt
```

15 network copies (13 shared files + `moving_control` + 2 copies of `stop_control`). `stride_nominal.pt` is not used.

## The parts that differ from the default

**StopSelector** (nominal slot). `t = clamp(1 − |vx_cmd| / 0.5, 0, 1)` on the newest command frame (`obs[:, 15]`),
`w = t²(3 − 2t)`, output `a_moving + w·(a_stop − a_moving)`. Full stop actor at a zero command; the moving actor alone
from |vx| ≥ 0.5. Stateless apart from the two actors' own state.

**SpeedBlend** (robust slot): `a = a_stop + 0.25·(a_robust − a_stop)`, i.e. 75 % stop-trained actor + 25 % Stride
robust. This is an action blend, not averaged weights. The stop actor here is a separate copy with its own runtime state.

**Confidence-recovery release** (StrideV3, alternative only). A `release_weight` rises by 0.02 per call (over 1 s) while
all of these hold, and resets to 0 the moment one fails:
- StrideV3 has run at least `probe_after_s` = 3 s (150 calls) since its last reset (`age`, counted on every call, not
  only while sprinting);
- no physical guard and no noise guard is active;
- the newest command is ≥ 6.5 m/s;
- pose fraction > 0.999.

Recovery's weight is multiplied by `(1 − release_weight)`. Recovery can engage from 6.0 m/s (default 7.0).
StrideRetry warmup 0 (default 75).

**LatchedAccelerationClamp** (outermost; extends the default `Clamp`).
1. The inner tree is isolated: it sees its own last 6 raw actions in `last_action`; non-finite actions become 0.
2. Current window, as the default `Clamp`, for each leg joint at the newest q, dq:
   - hip / thigh driving side `max(0, min(38.71, 53.34 − 0.9759|w| − 0.04997 w²))` N·m, 0 above 24.3 rad/s;
   - knee `2·T(2|w|)`;
   - braking side flat at the plateau;
   - wheels on the simulator's law.
3. Latch: `fast_seen` turns on the first time the newest command is ≥ 6.5 m/s and stays on until `reset()`, through
   braking.
4. When latched:
   - acceleration is estimated from 40 ms of joint-velocity history: `acc = (dq − dq_2_frames_ago) / 0.04`;
   - position and speed are forecast 25 ms ahead (constant acceleration);
   - the target is held inside both the current and the future window;
   - if their intersection is empty, the current window wins.
5. It is a prediction, not a guarantee under contact impulses.

## Unchanged from the default

SpeedBands, BrakeRamp, InputClip, SlowOrStride, SlowNet, PoseControl, the gallop, slow and shove nets, the Stride v3
pose / robust / sprint / recovery / confidence / grip nets, the clamp constants and `deploy.yaml`.

## Default submission, for reference (unchanged, `submission/final.pt` `11b37a79…`)

`Clamp(cap 1.0) > SpeedBands(1.5 / 1.2 / 6.5 / 6.0) > BrakeRamp > InputClip > SlowOrStride(2.0 / 2.5) >
{SlowNet(slow_calm, slow_shove), StrideRetry(warmup 75) > StrideV3(threshold 0.9, recovery 0.35, recovery_min_speed 7.0)
> {PoseControl(stride_nominal, stride_pose), robust, sprint, recovery, conf ×3, grip ×3}}`, with the gallop as SpeedBands'
mid net. 14 networks, 2,958,726 parameters.

## State and reset

- Stateful: the clamp's action history and `fast_seen` latch; SpeedBands, BrakeRamp, SlowOrStride and SlowNet state;
  StrideRetry counters; StrideV3 sprint weight, guards, recovery hold and `release_weight`; each actor's heading filters.
- `reset()` at episode start clears all of them, including `fast_seen`. One call per 20 ms, batch 1.

## Deployment contract (`01_policy/deploy.yaml`, byte-identical to `submission/deploy.yaml`)

| Field | Value |
|---|---|
| policy_dt | 0.02 s |
| declared sim_dt × decimation | 0.005 × 4 |
| observation | 6 frames × 60, `term_major_oldest_first`, 360 values |
| commands | vx −1.0…8.5, vy ±0.5, wz ±1.0 |
| default pose (thigh / calf) | front 0.65 / −1.44, rear 0.87 / −1.37528 |

## Artefact hashes (sha256)

| File | sha256 |
|---|---|
| `01_policy/final.pt` (tested) | `a4a5828e3f5fa54f6e9a9895ab30f3c107a2983aa1b51c698197f9f8982aff82` |
| `01_policy/deploy.yaml` | `f230fa8fa4c1ccf98a14efca31ac3cb682fdfbd1e680569513e2ac5be6dbe894` |
| `02_source/actors/moving_control.pt` | `6469b1ba5ee2e9212f1d750d296cb582e698dbb8e9e14b7209d6925cc50e2c9b` |
| `02_source/actors/stop_control.pt` | `952a92dbd7d43b6970277efe40f15ece60dae5817a5930a474a8a7a3abb3bd76` |
| `04_training/stop_training_checkpoint.pt` | `f83979082e70d7fe2160b35ee2142b69864c7c54d7bd74dfa9f8b7fb7a46551c` |
| shared `nets/gallop.pt` | `c4f593231c8fea4bc3d67fcca99df514ee700f83d372bba7c6a40cbdb190946b` |
| shared `nets/slow_calm.pt` | `e93deb5112964734efa4dc618c6c30cfbfceae92599b715cd5b2115ea107c27c` |
| shared `nets/slow_shove.pt` | `ec12c0023cc26b089de6c3a81d6ae676cad1190d37f4e0d91227e34d3685a767` |
| shared `nets/stride_sprint.pt` | `a9869f2805c4cd35dd26e639d67aeade165fcebffd42a203ba8cd48dc089afdf` |
| other shared nets | as `policy/nets/SHA256SUMS` and `02_source/provenance.json` |
| default `submission/final.pt` | `11b37a799a5ca75397038eb6f5d21e2289b1e1b2ce532fa9f18a46bb8273a662` |

## Build verification (29 Nov)

| Check | Result |
|---|---|
| alternative `02_source/build.py` | 3,072 stateful steps, max action difference 0.0, 13 shared hashes checked |
| all inputs vs `provenance.json` | match |
| default `policy/build.py --check submission/final.pt` | 0 over 3,072 stateful steps |
| default unchanged since `894a4f8` | only docs and `policy/alternatives/` changed |
| timing | not measured for the alternative. Default v2: mean 2.84, p99 3.22 ms, 1 thread, loaded laptop (owner). No Raspberry Pi 4B timing |
| export | `torch.jit.script` only; no trace or ONNX parity |
