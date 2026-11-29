# Model card: speed bands v4 (`final.pt`)

Speed bands v3 with two networks retrained, a gentler brake ramp, and a hole escape around the whole tree.

1. **Robust net from the gallop.** `policy/nets/stride_robust.pt` is Stride v3's robust recipe started from the sideways
   gallop, with half the worlds on the measured leg-actuator curve (`outer_policy_training/gallop_robust/`). It drives
   the first ~1.5 s of a dash from standstill.
2. **Rolling slow net with less hip tuck.** `policy/nets/slow_calm.pt` is v3's slow net taught to roll on its wheels up to
   3 m/s with a posture guard (knees at least 0.15 m above their wheel's bottom, pitch within 10°, body at least
   0.34 m up), then a hip tuck-in penalty (`outer_policy_training/slow_net_sideways/` stages 08-09). At 3 m/s its hips
   sit 6° inward instead of 15°.
3. **Brake ramp at 6 m/s², no span limit.** v3's ramp cut Stride's command from 8.5 to 2.4 m/s in one step on a hard
   brake, so Stride switched nets at full speed. On the measured motor curve that ended in a self-collision 0.28 s
   after the brake, with a knee 2 cm off the ground.
4. **Hole escape.** When the wheels stall under a forward command for 2 s with the body still, the policy backs up for
   0.8 s and then charges with the shove net until the wheels turn freely (`Unstick` in `policy/blocks.py`). It climbs
   out of a 14 cm concave pothole in about 5 s at 1-2 m/s commands; every earlier build stays stuck there.

The gallop, the sprint net, the shove net and the rest of Stride are v3's. Both retrained networks hold the hip side
joints to ±25° (`policy/hip_clamp.py`, applied at export).

| commanded speed | policy that drives |
|---|---|
| below 2.5 m/s | **outer**: the slow nets (calm, and the shove net during shoves) |
| 2.5 to 6.5 m/s | **gallop** |
| above 6.5 m/s | **outer**: the gallop up to 7 (in Stride's nominal slot), blended through the robust net into the sprint net from 7 to 7.5, the sprint net above |

## Interface
- **Input:** the stock 360-value deploy observation (`deploy.yaml`), 50 Hz. `deploy.yaml` is byte-identical to v3's.
- **Output:** 16 actions (12 leg joints, 4 wheels).
- **Commands:** vx -1..8.5 m/s, vy ±0.5 m/s, wz ±1 rad/s, plus the pose commands. Larger commands are clipped to these ranges.
- **Internal state:** heading filters in every actor and the switching blocks' timers, so `final.pt` must be called once per control step; `reset()` resets all of it.
- **Size:** 3.32 M parameters, 14 MB (v3: 2.96 M; the escape runs its own copy of the shove net).

## Evaluation

**Arena:** 28 suites at seeds 42 and 43, 4,640 runs per policy, the back-tester's default physics (MuJoCo RK4 at its
standard 5 ms step), true tilt, no sensor noise. Unsafe run = a fall (tilt over 70°) or any two parts touching.
Flat dash = best 2 s on the two speed suites.

| policy | motors | falls | self-collisions | unsafe runs | progress | flat dash best 2 s |
|---|---|---|---|---|---|---|
| **v4** | simulator | 391 | 334 | **725** | 0.723 | 7.55 / 7.46 m/s |
| v3 | simulator | 390 | 424 | 813 | 0.712 | 7.54 / 7.37 m/s |
| **v4** | measured curve | 316 | 374 | **688** | 0.740 | 8.42 / 8.42 m/s |
| v3 | measured curve | 280 | 448 | 726 | 0.726 | 8.26 / 8.23 m/s |

v3's simulator-motor row was run on a different machine from the others (cross-machine differences in this arena have
been about 3 %). v4 has fewer unsafe runs than v3 on both motor models, mostly fewer self-collisions, and the same or a
slightly faster flat dash.

**Realistic suite** of the final-eval/version-1 branch: its 21 cases (flat dashes with 0 and 5 kg, grass, marble, wet
patches, grip drop, roots, ±5° slopes, cross slope), the organisers' physics (0.5 ms RK4), the measured leg-actuator
curve, Mahony attitude (kp 0.5), the hardware sensor-noise file and 5 ms action delays, seed 42 only.

| policy | safe cases | flat 8.5 dash: 100 m | flat dash best 2 s | mean best 2 s over the 16 dashes |
|---|---|---|---|---|
| **v4** | **18 / 21** | **19.25 s** | **7.89 m/s** | **6.67 m/s** |
| v3 | 17 / 21 | 19.62 s | 6.62 m/s | 5.38 m/s |

v4 fails the tussock dash, the marble dash and the cross-slope dash. With the true tilt instead of the Mahony estimate
(otherwise the same flat dash), v4 runs 100 m in 14.48 s with a best 2 s of 9.04 m/s: most of the 100 m time on this
suite is lost to the tilt estimate, which is off by 11.7° on average and 22° at most on the flat dash. The sprint net was
trained on the true tilt and slows down when the estimate leans under acceleration.

**Command sweep** (10 s from standstill per command, the back-tester's default physics, simulator motors, mean forward
speed over the second half; measured on the same networks with v3's brake ramp and no escape, no falls in 28 runs): cmd
1-8 m/s give 1.24, 2.08, 3.25, 4.57, 5.39, 6.01, 6.47, 6.96 m/s at friction 0.4 (7.28 at cmd 8 and friction 0.2).

**Starts and brakes** (the back-tester's default physics; lowest knee height above the ground / largest nose-down pitch):

| case | motors | v4 | v4 with v3's brake ramp |
|---|---|---|---|
| standing start to 8.5 | simulator | 0.117 m / 6.3° | same |
| standing start to 8.5 | measured | 0.118 m / 5.6° | same |
| brake 8.5 to 0 | simulator | 0.113 m / 7.5° | 0.017 m / 15.9° |
| brake 8.5 to 0 | measured | 0.113 m / 12.4° | 0.023 m / 19.1°, self-collision |
| brake 6 to 0 | both | 0.20 m / 7-12° | same |

## Known limitations
- **Tilt estimate.** On the realistic suite the Mahony estimate costs about 4.8 s over 100 m (19.25 s against 14.48 s
  with the true tilt) and three dash cases fail. All networks were trained on the true tilt.
- **Standing start:** about 1 s after a standing start the gallop takes over at 2.5 m/s and crouches, bringing the knees
  to 0.10-0.12 m above the ground (standing: 0.24 m). The slow net alone keeps them above 0.23 m.
- **The realistic suite was run at one seed.**
- **No torque limit,** as in v3: the calves ask for up to 170-180 N·m in spikes at a sprint; the calf motor peaks at about 77 N·m.
- **Reverse is driven by the gallop,** which trained only down to -0.5 m/s.
- **The hole escape** gets out of the 14 cm pothole; it does not get out of the 20 and 24 cm ones.
- **Sim only.** Nothing here has run on the real robot.

## Checksums (sha256)
- `final.pt`: `19fefec87473035670e5dda5d16b022c2489b44162a0c4151b98646ff3e17147`. `python -I policy/build.py <out> --check submission/final.pt` rebuilds it from `policy/nets/` with max action difference 0 over 3,072 stateful steps.
- `final_weights.pt`: `fd636ec7d34f73bce0a758d7f0bb3c7c55eda0e297a450181aaa0f1c8d264602`, the sideways gallop's raw checkpoint (`gallop_chain/stages/13_pushes_1p6_exported_gallop`, `model_2400`), unchanged from v3. `agent.yaml` is that stage's own, also unchanged.
