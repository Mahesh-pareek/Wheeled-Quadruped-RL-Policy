# Exact final architecture: PR #37 (speed bands v3)

Verified 29 Nov from `tree/policy/tree.py`, `tree/policy/blocks.py` and `tree/submission/deploy.yaml` @ `3566375`.
`final.pt` rebuilds with action difference 0 over 3,072 stateful steps (see `../source/RECONSTRUCTION_PROCEDURE.md`).

## Graph, in execution order

```text
final.pt   (TorchScript, input float32 (1, 360), output 16 actions, one call per 20 ms)
└─ SpeedBands  lo_up 2.5, lo_dn 2.2, hi_up 6.5, hi_dn 6.0, decel 3.0, fade 0.2 s
   ├─ mid: gallop ........................................ nets/gallop.pt  (sideways gallop, stage 13, hip clamp ±25°)
   └─ outer: BrakeRamp  decel 3.0, span 2.4, gate 2.5
      └─ InputClip  every input to its deploy range
         └─ SlowOrStride  sw_lo 2.5, sw_hi 3.0, fade 0.2 s, wheel_gain 2.0, decay 3.0, rev_min −0.5
            ├─ slow side: SlowNet  on_lo 1.4, on_hi 2.2, roll_k 0.7, hold_s 1.0, in_s 0.1, out_s 0.4
            │  ├─ calm .... nets/slow_calm.pt   (sideways spikepush600, hip clamp ±25°)
            │  └─ shove ... nets/slow_shove.pt  (hh400)
            └─ fast side: StrideRetry  warmup 75 ticks, retry 1.5 s
               └─ StrideV3  threshold −1, recovery_confidence_threshold −1 (gate and recovery off), sprint_from 99,
                            warmup 1.5 s, terrain_low 7.0, terrain_high 7.5, low_grip_cap 5.5, sprint_rise 0.05,
                            guards tilt 0.4 / rate 10.5 / innovation 0.095
                  ├─ base = PoseControl  scales 0.06 / 0.08 / 0.06, crouch_only
                  │  ├─ nominal ... nets/gallop.pt         (stride_nominal_net "gallop": up to 7 m/s and reverse)
                  │  └─ pose ...... nets/stride_pose.pt    Stride v3
                  ├─ robust ....... nets/stride_robust.pt  Stride v3 (7.0–7.5 m/s)
                  ├─ sprint ....... nets/stride_sprint.pt  gallop-trained, calf free, hip clamp ±25° (blended in 7.0 → 7.5)
                  ├─ recovery ..... nets/stride_recovery.pt  (off)
                  ├─ sprint confidence ×3 .. unused (gate off)
                  └─ grip ×3 .............. minimum caps robust at 5.5 m/s on low grip
no torque clamp (clamp_on False)
```

14 network files (`gallop.pt` is loaded twice, so the tree holds 15 network copies). 2,958,726 parameters. Every
network runs on every call.

## Router and blends

| Block | Rule |
|---|---|
| SpeedBands | Band speed s = command, falling at ≤ 3 m/s². Gallop at s ≥ 2.5, back to outer below 2.2. Outer again at s ≥ 6.5, gallop again below 6.0. 0.2 s crossfade. Reverse and pose commands always go to outer. |
| BrakeRamp | A brake that starts above 2.5 m/s lowers the forward command the inner tree sees at ≤ 3 m/s², never more than 2.4 above the real command. Rises, and brakes starting at or below 2.5, pass unchanged. |
| SlowOrStride | Speed memory = max(command, decaying memory), held up by the wheel speed. Stride at ≥ 3.0, slow at ≤ 2.5, 0.2 s crossfade. Reverse below −0.5 and pose commands force Stride. |
| SlowNet | `dist = max(|wz − wz_cmd|, 0.7·|wx|)` (gyro, rad/s). Shove weight = smoothstep of dist over 1.4–2.2. Latches at weight ≥ 0.5 until dist ≤ 1.4 for 1.0 s. Latch rises over 0.1 s, falls over 0.4 s. Output `(1 − u)·calm + u·shove`. |
| StrideV3 | Nominal (the gallop) below 7.0; robust 7.0–7.5; sprint blended in from 7.0 to 7.5 m/s. Gate and recovery off. Low grip caps robust at 5.5 m/s. |

In effect, by speed: slow_calm (+ hh400 on a shove) below 2.5 m/s; gallop 2.5–6.5 m/s; Stride above 6.5 m/s, where the
gallop drives again in the nominal slot until 7.0 and the sprint takes over by 7.5.

## Clamps

- **Hip clamp** (±25° hip side-joint target about the default): baked into `gallop.pt`, `slow_calm.pt` and
  `stride_sprint.pt` at export (`policy/hip_clamp.py`). Not a tree block.
- **Torque clamp** (`clamp_on: true`, off by default): outermost wrapper.
  - Measured actuator curve on the driving side; braking side mirrored. Wheels at `wheel_cap 0.9` × the simulator's
    law; `cap 1.0`.
  - The inner tree is isolated: it is fed its own last 6 raw actions in `last_action`.
  - v3 with the clamp on has not been through the arena.

## Reverse

Reverse below −0.5 m/s goes to Stride's nominal slot, which is the gallop (trained down to −0.5). Owner re-measured,
flat, 15 s: cmd −1.0 → −1.04 m/s, no fall, tilt ≤ 4.9°, both motor models; cmd −0.5 → −0.55 m/s. Not tested on rough
ground or with payload.

## State and reset

- Stateful: SpeedBands band speed and fade, BrakeRamp seen command, SlowOrStride memory and fade, SlowNet latch,
  counter and weight, StrideRetry counters, StrideV3 sprint weight and guards, each net's heading filters, and the
  clamp's action history (if on).
- The state lives in buffers updated in place; switching uses `torch.where` blends.
- `reset()` at episode start. A backfilled history also resets SlowNet.
- One call per 20 ms. Batch size 1.

## Deployment contract (`submission/deploy.yaml`, identical to PR #28's)

| Field | Value |
|---|---|
| policy_dt | 0.02 s |
| declared sim_dt × decimation | 0.005 × 4 (gallop stages 10–13 and the sprint trained at 0.0025 × 8) |
| observation | 6 frames × 60, `term_major_oldest_first`, 360 values |
| commands | vx −1.0…8.5, vy ±0.5, wz ±1.0 |
| default pose (thigh / calf) | front 0.65 / −1.44, rear 0.87 / −1.37528 |

## Artefact hashes (sha256)

| File | sha256 |
|---|---|
| `submission/final.pt` | `21b083ae3c59cb2d7ed3694c9529c7579d1bf808ff23f1a2a9a502bfb23b7319` |
| `submission/final_weights.pt` | `fd636ec7d34f73bce0a758d7f0bb3c7c55eda0e297a450181aaa0f1c8d264602` |
| `submission/deploy.yaml` | `f230fa8fa4c1ccf98a14efca31ac3cb682fdfbd1e680569513e2ac5be6dbe894` |
| `nets/gallop.pt` | `6ad777ac9cbcae6a7be707177040dac93851c7ab3e442d80f2676d6b446e4efe` |
| `nets/slow_calm.pt` | `b814ea10acdcc781f979da1733b468ae214d8572127f54a37553a2486a21a17a` |
| `nets/slow_shove.pt` | `ec12c0023cc26b089de6c3a81d6ae676cad1190d37f4e0d91227e34d3685a767` |
| `nets/stride_sprint.pt` | `3f02fcd29d5f83f1f4cad25934a6cb109e78c2434a65f267c4a1b0dc67d293d7` |
| `nets/stride_pose.pt` | `6de92c69048c060a898b5142fb1909ba0d47489b3bb9c16b1d03e62b6e38b90f` |
| `nets/stride_robust.pt` | `9f76cb5f300414db2a12f7cdd71921f08eceb405e3a79ca7b9a415db651ad82d` |
| `nets/stride_recovery.pt` | `1b955f6b2a0d70011400f16389e2019da0ab700b69069e58014b725c4a386bed` |
| `nets/stride_nominal.pt` (variant only) | `64807be5ba1a67f67ea084529f588694e6bcc78c2525eac4ec2b2c18027a1ece` |
| `nets/stride_sprint_conf_0/1/2.pt` | `41c071c9…`, `aaca6b86…`, `7fb56dde…` |
| `nets/stride_grip_0/1/2.pt` | `e64274b0…`, `791cfb8d…`, `79a3edc8…` |

Shared byte-for-byte with PR #28: `slow_shove.pt`, the Stride v3 pose / robust / recovery / confidence / grip nets,
`stride_nominal.pt` and `deploy.yaml`. Different from PR #28: `gallop.pt`, `slow_calm.pt`, `stride_sprint.pt`.

## Build verification (29 Nov)

| Check | Result |
|---|---|
| `build.py --check submission/final.pt` | 0 over 3,072 stateful steps |
| each exported net vs a fresh export of its checkpoint | 0 (per the stage records; not re-run here) |
| laptop timing (owner) | torch 2.13.0, 1 thread, 200 warm-up + 3,000 calls at cmd 8.5, laptop under load: mean 2.48, p99 2.80, max 3.0 ms. Not timed on a Raspberry Pi 4B |
| export | `torch.jit.script` only; no trace or ONNX parity |

## Known problems (owner, 29 Nov)

- Less safe than v2 in the arena (346 vs 138 falls). The owner recommends v2 as the final on safety.
- Sprint heading drift: 9.8 m lateral over a 20 s full-stick dash on measured motors. Cause:
  `GATE_VY_SCALE=1.0:7.0:0.1` in the sprint's training.
- Calf requests up to 176 N·m from the robust net in the first 1.5 s (Stride warm-up). The applied torque stays on the
  curve.
- The gallop stops at 10 cm steps; no step training, no fix in progress.
