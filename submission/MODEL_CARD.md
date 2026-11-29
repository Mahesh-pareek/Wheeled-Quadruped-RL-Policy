# Model card: speed bands v5 (`final.pt`)

Speed bands v4 with three changes for real sensors: the robust and sprint nets exported with the heading filter they
were trained with, a tilt estimator in front of the sprint net, and a gyro bias calibration while standing.

1. **Heading filter as trained.** Stride's robust and sprint nets were trained with a 20 s heading integrator fed by
   the Euler yaw rate (`heading_feat` in their `params/env.yaml`: `tau_i 20`, `yaw_rate_blend 1.0`). v4 exported both
   with the exporter's defaults (4 s, body-z rate). At a sprint the robot rocks in pitch and roll together, which turns
   it while the body-z rate averages near zero, so v4's sprint net never saw that turn. v5 re-exports both nets with
   the trained settings; their weights are unchanged.
2. **Tilt estimate.** `policy/nets/tilt_est.pt` is a small GRU that corrects the attitude filter's gravity
   (`outer_policy_training/tilt_estimator/`). `TiltFix` in `policy/blocks.py` runs it every step and uses its estimate
   from a forward command of 7 m/s, fully from 7.5 m/s, where the sprint net drives.
3. **Gyro calibration.** The 20 s integrator turns a 0.02 rad/s gyro bias into about 23° of heading error. `GyroCal`
   in `policy/blocks.py` averages the gyro while the robot stands still with a zero command (1 s time constant) and
   subtracts that bias from every gyro frame the networks see.

The gallop, the slow nets, the shove net, the brake ramp, the hole escape and the rest of Stride are v4's.

| commanded speed | policy that drives |
|---|---|
| below 2.5 m/s | **outer**: the slow nets (calm, and the shove net during shoves) |
| 2.5 to 6.5 m/s | **gallop** |
| above 6.5 m/s | **outer**: the gallop up to 7 (in Stride's nominal slot), blended through the robust net into the sprint net from 7 to 7.5, the sprint net above; the tilt estimate blends in over the same 7 to 7.5 |

## Interface
- **Input:** the stock 360-value deploy observation (`deploy.yaml`), 50 Hz. `deploy.yaml` is byte-identical to v4's.
- **Output:** 16 actions (12 leg joints, 4 wheels).
- **Commands:** vx -1..8.5 m/s, vy ±0.5 m/s, wz ±1 rad/s, plus the pose commands. Larger commands are clipped to these ranges.
- **Internal state:** heading filters in every actor, the tilt estimator's GRU state, the gyro bias and the switching
  blocks' timers, so `final.pt` must be called once per control step. `reset()` resets all of it except the gyro bias,
  which carries over between episodes like a calibration.
- **Size:** 3.35 M parameters, 14 MB (v4: 3.32 M; the estimator adds 32 k).

## Evaluation

**Arena:** 28 suites at seeds 42 and 43, 4,640 runs per policy, the back-tester's default physics (MuJoCo RK4 at its
standard 5 ms step), true tilt, no sensor noise. Unsafe run = a fall (tilt over 70°) or any two parts touching.
Flat dash = best 2 s on the two speed suites.

| policy | motors | falls | self-collisions | unsafe runs | progress | flat dash best 2 s |
|---|---|---|---|---|---|---|
| **v5** | simulator | 409 | 336 | **744** | 0.723 | 7.45 / 7.45 m/s |
| v4 | simulator | 391 | 334 | 725 | 0.723 | 7.55 / 7.46 m/s |
| **v5** | measured curve | 315 | 387 | **700** | 0.740 | 8.29 / 8.05 m/s |
| v4 | measured curve | 316 | 374 | 688 | 0.740 | 8.42 / 8.42 m/s |

v5 has 19 and 12 more unsafe runs than v4 (under 3 %). The heading re-export alone accounts for 12 and 8 of them (737
and 696), the tilt estimate and the calibration for the rest.

**Heading at speed** (perfect sensors, the back-tester's default physics, final heading error on the 8.5 m/s dash):

| motors | v4 | v5 networks |
|---|---|---|
| simulator | -9.8° | +2.6° |
| measured curve | -26.4° | +2.4° |

**Realistic suite** of the final-eval/version-1 branch: its 21 cases (flat dashes with 0 and 5 kg, grass, marble, wet
patches, grip drop, roots, ±5° slopes, cross slope), the organisers' physics (0.5 ms RK4), the measured leg-actuator
curve, Mahony attitude (kp 0.5), the hardware sensor-noise file and 5 ms action delays, seed 42 only.

| policy | safe cases | flat 8.5 dash: 100 m | flat dash best 2 s | mean best 2 s over the 16 dashes |
|---|---|---|---|---|
| **v5** | **20 / 21** | **14.13 s** | **8.75 m/s** | **7.46 m/s** |
| v4 | 18 / 21 | 19.25 s | 7.89 m/s | 6.67 m/s |

v5 passes the tussock, marble and cross-slope dashes that v4 failed; its one unsafe case is the marble full stop.

**Drift over 100 m from a standing start** (the realistic suite's cases and sensing, each starting with the robot
standing still before the command; flat 8.5 dash, sideways offset and heading at the finish line, seeds 42 / 43):

| policy | 100 m | sideways offset | heading | safe cases |
|---|---|---|---|---|
| **v5** | **15.17 / 15.31 s** | **+1.1 / -2.0 m** | **+10.0° / +2.3°** | 20 / 21, 21 / 21 |
| v4 | 21.17 / 21.47 s | -7.9 / -9.7 m | -11.4° / -12.1° | 20 / 21, 21 / 21 |

v5's unsafe case at seed 42 is a self-collision in the lane change.

**Command sweep** (10 s from standstill per command, the back-tester's default physics, mean forward speed over the
second half, no falls in 60 runs): cmd 1-9 m/s give 1.24, 2.08, 3.25, 4.57, 5.39, 6.01, 6.47, 7.37, 7.55 m/s on the
simulator motors at friction 0.4, and 1.24, 2.08, 3.25, 4.57, 5.39, 6.34, 6.69, 7.17, 7.19 m/s on the measured curve.
v4 gave 6.96 m/s at cmd 8 on the simulator motors at friction 0.4.

**Starts and brakes** (the back-tester's default physics; lowest knee height above the ground / largest nose-down pitch):

| case | motors | v5 | v4 |
|---|---|---|---|
| standing start to 8.5 | simulator | 0.116 m / 6.4° | 0.117 m / 6.3° |
| standing start to 8.5 | measured | 0.117 m / 7.1° | 0.118 m / 5.6° |
| brake 8.5 to 0 | simulator | 0.082 m / 10.4° | 0.113 m / 7.5° |
| brake 8.5 to 0 | measured | 0.068 m / 17.3° | 0.113 m / 12.4° |
| brake 6 to 0 | both | 0.20 m / 7-12° | same |

No case falls or self-collides. The hard brake from 8.5 m/s dips further than v4's; the cause is not yet isolated.

## Known limitations
- **The estimator only runs at a sprint.** Below 7 m/s the networks still see the attitude filter's tilt.
- **Hard brake from 8.5 m/s** dips further than v4's (knee 0.068 m above the ground, 17.3° nose down on the measured
  curve, against 0.113 m and 12.4°), without falling.
- **The gallop's own heading filter** integrates the body-z rate and drifts about -19° at 4 m/s on the simulator
  motors. An Euler-rate version at deploy time fixes that drift but adds 30-40 unsafe arena runs, so v5 keeps v4's gallop.
- **Gyro calibration needs a stand.** The bias is learned only while standing still with a zero command; a robot that
  starts moving at once runs on the uncorrected gyro.
- **The realistic suite was run at one seed.**
- **No torque limit,** as in v4: the calves ask for up to 170-180 N·m in spikes at a sprint; the calf motor peaks at about 77 N·m.
- **Reverse is driven by the gallop,** which trained only down to -0.5 m/s.
- **The hole escape** gets out of the 14 cm pothole; it does not get out of the 20 and 24 cm ones.
- **Sim only.** Nothing here has run on the real robot.

## Checksums (sha256)
- `final.pt`: `9a836a79fb13de5b19dd33682dc0a19b1f7372b4d310ecebf3dc053d55609195`. `python -I policy/build.py <out> --check submission/final.pt` rebuilds it from `policy/nets/` with max action difference 0 over 3,072 stateful steps.
- `final_weights.pt`: `fd636ec7d34f73bce0a758d7f0bb3c7c55eda0e297a450181aaa0f1c8d264602`, the sideways gallop's raw checkpoint (`gallop_chain/stages/13_pushes_1p6_exported_gallop`, `model_2400`), unchanged from v4. `agent.yaml` is that stage's own, also unchanged.
