# Model card: speed bands v4 (`final.pt`)

Speed bands v3 with three networks retrained, a gentler brake ramp, and a hole escape around the whole tree.

1. **Sprint net trained on an IMU-filter tilt.** `policy/nets/stride_sprint.pt` is v3's gallop-trained sprint net with
   400 more iterations in which 90 % of the episodes see the tilt the way an attitude filter reports it (a gravity
   estimate pulled towards the accelerometer with a 1-3 s time constant, so it leans under acceleration) plus a small
   gyro bias (`outer_policy_training/gallop_sprint/03_attitude_filter_exported_stride_sprint/`). The realistic preset of
   the final-eval/version-1 branch estimates tilt with a Mahony filter (kp 0.5); on its flat 8.5 m/s dash that estimate
   is off by 11.7° on average and 22° at most, and v3's sprint net, trained on the true tilt, slows down there.
2. **Robust net from the gallop.** `policy/nets/stride_robust.pt` is Stride v3's robust recipe started from the sideways
   gallop, with half the worlds on the measured leg-actuator curve (`outer_policy_training/gallop_robust/`). It drives
   the first ~1.5 s of a dash from standstill.
3. **Rolling slow net with less hip tuck.** `policy/nets/slow_calm.pt` is v3's slow net taught to roll on its wheels up to
   3 m/s with a posture guard (knees at least 0.15 m above their wheel's bottom, pitch within 10°, body at least
   0.34 m up), then a hip tuck-in penalty (`outer_policy_training/slow_net_sideways/` stages 08-09). At 3 m/s its hips
   sit 6° inward instead of 15°.
4. **Brake ramp at 6 m/s², no span limit.** v3's ramp cut Stride's command from 8.5 to 2.4 m/s in one step on a hard
   brake, so Stride switched nets at full speed. On the measured motor curve that ended in a self-collision 0.28 s
   after the brake, with a knee 2 cm off the ground.
5. **Hole escape.** When the wheels stall under a forward command for 2 s with the body still, the policy backs up for
   0.8 s and then charges with the shove net until the wheels turn freely (`Unstick` in `policy/blocks.py`). It climbs
   out of a 14 cm concave pothole in about 5 s at 1-2 m/s commands; every earlier build stays stuck there.

The gallop, the shove net and the rest of Stride are v3's. All three retrained networks hold the hip side joints to ±25°
(`policy/hip_clamp.py`, applied at export).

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

**Realistic suite** of the final-eval/version-1 branch: its 21 cases (flat dashes with 0 and 5 kg, grass, marble, wet
patches, grip drop, roots, ±5° slopes, cross slope), the organisers' physics (0.5 ms RK4), the measured leg-actuator
curve, Mahony attitude (kp 0.5), the hardware sensor-noise file and 5 ms action delays, seed 42 only.

| policy | safe cases | flat 8.5 dash: 100 m | flat dash best 2 s | mean best 2 s over the 16 dashes |
|---|---|---|---|---|
| **v4** | **21 / 21** | **15.29 s** | **8.65 m/s** | **7.74 m/s** |
| v4 with v3's sprint net | 18 / 21 | 19.25 s | 7.89 m/s | 6.67 m/s |
| v3 | 17 / 21 | 19.62 s | 6.62 m/s | 5.38 m/s |

v4 passes the three cases the build with v3's sprint net fails (tussock dash, marble dash, cross-slope dash). With the
true tilt instead of the Mahony estimate (otherwise the same flat dash), v4 runs 100 m in 15.04 s with a best 2 s of
7.82 m/s; the build with v3's sprint net runs 14.48 s and 9.04 m/s.

**Arena:** 28 suites at seeds 42 and 43, 4,640 runs per policy, the back-tester's default physics (MuJoCo RK4 at its
standard 5 ms step), true tilt, no sensor noise. Unsafe run = a fall (tilt over 70°) or any two parts touching.
Flat dash = best 2 s on the two speed suites.

| policy | motors | falls | self-collisions | unsafe runs | progress | flat dash best 2 s |
|---|---|---|---|---|---|---|
| **v4** | simulator | 386 | 352 | 738 | 0.720 | 5.72 / 5.74 m/s |
| v4 with v3's sprint net | simulator | 391 | 334 | 725 | 0.723 | 7.55 / 7.46 m/s |
| v3 | simulator | 390 | 424 | 813 | 0.712 | 7.54 / 7.37 m/s |
| **v4** | measured curve | 323 | 368 | 690 | 0.740 | 7.41 / 7.66 m/s |
| v4 with v3's sprint net | measured curve | 316 | 374 | 688 | 0.740 | 8.42 / 8.42 m/s |
| v3 | measured curve | 280 | 448 | 726 | 0.726 | 8.26 / 8.23 m/s |

v3's simulator-motor row was run on a different machine from the others (cross-machine differences in this arena have
been about 3 %). v4 has fewer unsafe runs than v3 on both motor models, mostly fewer self-collisions. Its flat dash in
this arena is slower: 1.8 m/s on simulator motors, 0.6-1.0 m/s on the measured curve.

**Command sweep** (10 s from standstill per command, the back-tester's default physics, simulator motors, mean forward
speed over the second half, no falls in 30 runs): cmd 1-7 m/s give 1.24, 2.08, 3.25, 4.57, 5.39, 6.01, 6.47 m/s at
friction 0.4 (the same as with v3's sprint net, which drives only from 7 m/s); cmd 8 and 8.5+ give 5.87 and 5.85 m/s.
On the measured motor curve (no falls in 30 runs): cmd 6, 7, 8, 8.5+ give 6.34, 6.69, 7.01, 7.17 m/s at friction 0.4
(6.52, 6.68, 6.75, 6.66 at 0.2).

**Starts and brakes** (the back-tester's default physics; lowest knee height above the ground / largest nose-down pitch):

| case | motors | v4 | v4 with v3's sprint net | v4 with v3's sprint net and v3's brake ramp |
|---|---|---|---|---|
| standing start to 8.5 | simulator | 0.117 m / 9.3° | 0.117 m / 6.3° | 0.117 m / 6.3° |
| standing start to 8.5 | measured | 0.118 m / 7.2° | 0.118 m / 5.6° | 0.118 m / 5.6° |
| brake 8.5 to 0 | simulator | **0.018 m / 17.4°** | 0.113 m / 7.5° | 0.017 m / 15.9° |
| brake 8.5 to 0 | measured | 0.095 m / 14.0° | 0.113 m / 12.4° | 0.023 m / 19.1°, self-collision |
| brake 6 to 0 | both | 0.20 m / 7-12° | same | same |

## Known limitations
- **Hard brake from 8.5 m/s on simulator motors:** the new sprint net dips the nose 17° and brings a knee to 1.8 cm
  above the ground (with v3's sprint net and the new brake ramp: 11 cm, 7.5°). No run was unsafe, but the margin is gone.
  On the measured curve it keeps 9.5 cm.
- **Slower on the default physics.** In the arena and the command sweep (5 ms RK4) the new sprint net tops out at about
  5.9 m/s on simulator motors and 7.4-7.7 on the measured curve, against 7.5 and 8.4 m/s with v3's sprint net. It is
  faster only with the organisers' 0.5 ms physics, where it was evaluated with the Mahony estimate.
- **Lower peak with a perfect tilt reading:** 7.82 m/s best 2 s on the flat dash (v3's sprint net: 9.04).
- **The realistic suite was run at one seed.**
- **Standing start:** about 1 s after a standing start the gallop takes over at 2.5 m/s and crouches, bringing the knees
  to 0.10-0.12 m above the ground (standing: 0.24 m). The slow net alone keeps them above 0.23 m.
- **No torque limit,** as in v3: the calves ask for up to 170-180 N·m in spikes at a sprint; the calf motor peaks at about 77 N·m.
- **Reverse is driven by the gallop,** which trained only down to -0.5 m/s.
- **The hole escape** gets out of the 14 cm pothole; it does not get out of the 20 and 24 cm ones.
- **Sim only.** Nothing here has run on the real robot.

## Checksums (sha256)
- `final.pt`: `c6c6a2630d3e419fb4f4fe01eaa27d8fe4e2ba664cc617f532a9e13022b83301`. `python -I policy/build.py <out> --check submission/final.pt` rebuilds it from `policy/nets/` with max action difference 0 over 3,072 stateful steps.
- `final_weights.pt`: `fd636ec7d34f73bce0a758d7f0bb3c7c55eda0e297a450181aaa0f1c8d264602`, the sideways gallop's raw checkpoint (`gallop_chain/stages/13_pushes_1p6_exported_gallop`, `model_2400`), unchanged from v3. `agent.yaml` is that stage's own, also unchanged.
