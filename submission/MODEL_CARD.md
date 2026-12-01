# Model card: speed bands v5 with the IDH gallop (`final.pt`)

**This package is speed bands v5 with one network changed.** `policy/nets/gallop.pt` is v5's gallop chain stages 14–17
re-run with the Intrinsic Dynamics Head (IDH). The rest is v5's, unchanged:

- the other 10 networks;
- the tree;
- `deploy.yaml`;
- the parameter count, 3,306,609.

`submission/final_weights.pt` is the IDH stage-17 checkpoint (`model_600`). v5's own stage-17 checkpoint is back in
`gallop_chain/stages/17_tracking_knee_floor_exported_gallop/`.

- **What IDH adds (training only).**
  - A 128 → 16 head on the actor's last hidden layer predicts each joint's normalised motor torque.
  - An auxiliary loss trains that head into the trunk.
  - A small penalty on torque the policy cannot predict, set at 2 % of the mean |reward|.
  - The head is not exported, so the gallop has v5's exact inputs, outputs and tensors.
- **How it was trained.** Each of stages 14–17 used its own knob line, iteration count (1201 / 601 / 601 / 601) and
  pick, from stage 13's `model_2400`. With IDH off, the code reproduces each stage's `env.yaml` and `agent.yaml`
  exactly. Details: `gallop_chain/idh_stages/README.md`.
- **Results against v5** (same machine, tools and seeds; `gallop_chain/idh_stages/RESULTS.md`):
  - **Realism back-test, 310 runs:** 276 safe against 274, and 85 runs with roll over 17° against 97.
  - **G2:** 82/84 safe against 81/84, mean score 5.10 against 5.08. The worst run is lower (4.65 against 4.91).
  - **DriveLab dashes on smooth ground:** about 1° less peak tilt and 0.5 s faster per 100 m.
  - **Grass with holes:** no better. Both policies finish 3 of 7 dashes, failing different ones.

The sections below are v5's model card and describe everything else in the package.

---

# Model card: speed bands v5 (`final.pt`)

Speed bands v4 made ready for the robot's real sensors, with a new gallop and new
slow nets. Changes relative to v4:

1. **New gallop** (`policy/nets/gallop.pt`): gallop chain stages 14-17 (`gallop_chain/stages/`), trained on from v4's
   stage 13. Its heading feature integrates the Euler yaw rate instead of the body-z rate (stage 13 drifted about -19°
   in 15 s at 4 m/s); it is trained on the projected gravity of a Mahony filter with gyro bias (the robot's attitude
   filter) instead of the true tilt; it tracks the command from both sides up to 9 m/s with a heading-drift penalty;
   and it keeps its knees at least 0.13 m up. Stage 17's checkpoint is `final_weights.pt`.
2. **New slow nets.** `slow_calm.pt` (`outer_policy_training/slow_net_sideways/10_rolling_up_to_4_exported_slow_calm/`)
   is v4's rolling slow net trained to roll up to 4 m/s, so that it, not the gallop, drives a 3 m/s command (2.88 m/s
   on its own, legs still). `slow_shove.pt` (`.../11_force_shoves_exported_slow_shove/`) is that net trained under
   100-300 N force shoves; it drives during shoves and in the hole escape, replacing v4's shove net
   (`policy/training/slow_shove_02_final/`). The shove switch reacts earlier (`slow_net` on_lo/on_hi 1.0/1.8, v4 1.4/2.2).
3. **Bands moved up:** slow nets below 3.05 m/s (v4: 2.5), the gallop from 3.05 to 6.5 (hand-back 2.8 / 6.0), Stride's
   switch at 3.05 / 3.5 (v4: 2.5 / 3.0). In the gallop's band a falling command lowers the band speed at 2 m/s² (v4: 3).
4. **Speed-up ramp** (`RiseRamp`): a rising command climbs at 2.5 m/s² to 3 m/s and holds there 0.5 s, so the slow net
   settles before the gallop takes over; above 3 m/s the command passes straight on.
5. **Turn in place** on the gallop: a yaw command of at least 0.3 rad/s at a forward command under 0.5 m/s goes to the
   gallop, with its yaw command raised by an integral of the gyro's yaw-rate error.
6. **Heading hold** (`HeadHold`): a heading and sideways hold with no leak, added to the turn command from 0.5 to
   7.25 m/s while driving straight, aimed at the gallop's measured sideslip. It lets go after a shove, a large roll or
   an unexpected yaw rate; without that release its corrections doubled the arena's self-collisions under shoves.
7. **Real-sensor fixes** (from an earlier v5 build): the robust and sprint nets exported with the
   heading filter they were trained with (20 s, Euler yaw rate; v4 used the exporter's 4 s body-z defaults); a tilt
   estimator (`nets/tilt_est.pt`, `TiltFix`) in place of the attitude filter's tilt from 7 to 7.5 m/s, where the
   sprint net drives; a gyro-bias calibration while standing (`GyroCal`), which also undoes the tilt the bias causes in
   the attitude filter (`tilt_kp` 0.5) and tracks the yaw bias from wheel odometry below 3.05 m/s.
8. **Torque backstop** (`Clamp`; v4 had none): each leg PD target is held inside the measured actuator curve widened by
   one plateau, so only large excursions are cut; the inner policy sees its own unclamped actions.
9. **Faster.** A network whose output is unused this step only updates its heading filter, and a network used twice
   shares its weights. The scalar bookkeeping around the networks (heading filters, Stride's guards, gyro calibration,
   the episode-start test and the band and steep-climb logic) reads each step's observation and state once into plain
   numbers instead of running thousands of one-element tensor operations: about 1,700 operations per step instead of
   3,800. One step takes about 0.85 ms instead of 1.45 ms (idle laptop, one thread, the default `torch.no_grad()`;
   0.71 against 1.17 ms with `torch.inference_mode()`), all inside `final.pt`, so the robot's runner needs no change.
   The scalar logic runs in double precision where the tensors were single, so actions differ from running every net
   in single precision by at most 1.35e-3 (3,072 stateful steps). `final.pt` is 10.7 MB instead of 13.5 MB (Stride's
   unused control actor and sprint-confidence classifiers are left out).
10. **Steep climbs** (`SpeedBands`). The networks learned on flat ground to keep gravity straight down in the body frame,
    so on a ramp they held the body closer to level with the world than to the ramp: on 20° at 1-3 m/s the body ran 7-10°
    nose-down relative to the plane, and below 3 m/s the rolling slow net slid back down a 25° ramp. `SpeedBands` now estimates the ground slope
    as the body pitch plus the ground's pitch under the body, taken from the four wheel centres (leg kinematics on the
    joint angles), smoothed over 0.5 s.
    - **Above 12° uphill for 0.5 s**, the gallop drives below 3.05 m/s as well, with a forward command of at least
      4 m/s, so it steps up the ramp instead of rolling. It hands back after 1 s below 8°.
    - **Above 5 m/s on such a ramp**, the gallop keeps driving with its forward command capped at 5 m/s, instead of
      the sprint nets taking over above 6.5. Those nets were never trained on ramps: at 8.5 m/s they made 0.58 m/s up
      20°, where the gallop makes 1.94 (15°: 2.29 -> 2.43 m/s; 10° is below the 12° switch and unchanged; 12 s from
      standstill, measured motors). The full command returns when the climb ends.
    - **While it climbs**, both children see the gravity tilted by the slope above 6-10°, so they hold the body parallel
      to the ramp. Only then: on flat ground the attitude filter leans nose-up while the gallop accelerates, and
      downhill the nets' level posture brakes better.
    - **Not on stairs.** The arena's 10 cm stairs average 27°, and starting the climb or the levelling there made the
      robot pitch over (32 falls in 80 stair runs, against none without the block). A riser shows up as one wheel's
      height under the body (leg kinematics, the four wheels' mean removed) changing by more than 4 cm within 0.1 s;
      rolling up a smooth ramp moves it at most 1.3 cm. For 2 s after a riser the climb does not start, and for 10 s
      after one it starts only while the wheels roll forward: stuck nose-up against a step the wheels stand still,
      while a robot slowing on a ramp is never near a riser.

Unchanged from v4: the weights of Stride's pose, robust, sprint, recovery and classifier networks (robust and sprint
re-exported with their trained heading filter, item 7), the brake ramp (6 m/s²) and the hole escape's logic (it now
charges with the new shove net).

| commanded speed | policy that drives |
|---|---|
| below 3.05 m/s | **outer**: the slow nets (calm, and the shove net during shoves), rolling on the wheels |
| 3.05 to 6.5 m/s | **gallop** |
| below 3.05 m/s on an uphill steeper than 12° (not on stairs) | **gallop**, forward command at least 4 m/s |
| above 5 m/s on an uphill steeper than 12° (not on stairs) | **gallop**, forward command capped at 5 m/s |
| above 6.5 m/s | **outer**: the gallop up to 7 (in Stride's nominal slot), blended through the robust net into the sprint net from 7 to 7.5, the sprint net above; the tilt estimate blends in over the same 7 to 7.5 |

`policy/README.md` has the full tree.

## Interface
- **Input:** the stock 360-value deploy observation (`deploy.yaml`), 50 Hz. `deploy.yaml` is byte-identical to v4's.
- **Output:** 16 actions (12 leg joints, 4 wheels).
- **Commands:** vx -1..8.5 m/s, vy ±0.5 m/s, wz ±1 rad/s, plus the pose commands. Larger commands are clipped to these ranges.
- **Internal state:** heading filters in every actor, the tilt estimator's GRU state, the gyro bias, the heading hold's
  integrals, the ramp and the switching blocks' timers, so `final.pt` must be called once per control step. `reset()`
  resets all of it except the gyro bias, which carries over between episodes like a calibration.
- **Size:** 2,583,542 parameters stored, 10.7 MB (v4: 3.32 M, 13.5 MB). The gallop and the shove net each fill two
  slots and share their weights; counted once per slot, the tree has 3,298,070.

**Why `deploy.yaml` differs from the gallop run's.** `final.pt` is a tree of 11 networks behind one contract, the
stock deploy observation, as in v3 and v4; `policy/build.py` copies `submission/deploy.yaml` unchanged. v4 was in the
same position: its `deploy.yaml` also differed from its gallop run's (stage 13). The gallop run's own `deploy.yaml`
(`gallop_chain/stages/17_tracking_knee_floor_exported_gallop/params/deploy.yaml`, stored once as stage 16's)
describes its training setup. Every difference from `submission/deploy.yaml`:
- an extra `heading_feat` observation term (62 values per frame instead of 60);
- 2.5 ms physics with decimation 8 (the contract: 5 ms with decimation 4; both 50 Hz);
- wider pose-command ranges and a forward-command range of -8.5..8.5 m/s (the contract: -1..8.5);
- the training-side observation functions `imu_ang_vel` and `mahony_projected_gravity` (the Mahony filter simulated in
  training; on the robot the attitude filter runs outside the policy and the policy reads its gravity as
  `projected_gravity`);
- the contract's own descriptor sections for the tree (`policy_state`, `conditional_command_limits`, `pose_gate`,
  `traction_gate`, `sprint_adapter` and two notes), which the run's file does not have.

Joint gains, action scale, default joint positions, observation scales and clips, and the history layout are the
same. Stage 13's run `deploy.yaml` differs from stage 16's only in the two observation function names, so the gallop is
exported with stage 13's params: `make_submission.py`, then `policy/hip_clamp.py` and `policy/euler_gallop.py`. The
wrapper computes the heading feature from the stock observation, so the exported gallop takes the stock contract.
`agent.yaml` is stage 17's own.

## Evaluation

The tables below were measured before the speed-up of item 9 (actions differ by at most 1.35e-3). Rechecked with this
`final.pt`:

- **Arena:** unsafe runs 647 on simulator motors (falls 340, self-collisions 307; before 650) and 661 on the measured
  curve (313, 350; before 651); progress 0.644 / 0.659 and dash speeds unchanged.
- **Gate** (measured curve): no falls or self-collisions. Second-half speeds stay within 0.05 m/s of the table, except
  cmd 7 at friction 1.0 (6.76 against 6.51), cmd 8 at friction 1.0 (8.37 against 8.24), cmd 8 at friction 0.5 (7.87 against
  8.43) and cmd 9 at friction 0.5 (8.56 against 7.71). Sideways offsets at 100 m stay within 5.1 m at every command (before:
  6.5 m at cmd 8). Brakes nose-down at most 10.0°, lowest knee 0.094 m, the 14 cm pothole escaped at cmds 1 and 2.
- **Steep ramps:** every case within 0.03 m/s of the table.

**Arena** (identical with and without the steep-climb block, item 10, in every count below; the 5 m/s climb cap in item 10 came after these runs and was not re-run here): 28 suites at seeds 42 and 43, 4,640 runs per policy, the back-tester's default physics (MuJoCo RK4 at its
standard 5 ms step), true tilt, no sensor noise. Unsafe run = a fall (tilt over 70°) or any two parts touching.
Flat dash = best 2 s on the flat and the top-speed dash suites. v4 was re-run with the same tool.

| policy | motors | falls | self-collisions | unsafe runs | progress | flat dash best 2 s |
|---|---|---|---|---|---|---|
| **v5** | simulator | 335 | 315 | **650** | 0.644 | 7.42 / 7.44 m/s |
| v4 | simulator | 391 | 334 | 725 | 0.685 | 7.55 / 7.46 m/s |
| **v5** | measured curve | 309 | 347 | **651** | 0.659 | 8.14 / 8.15 m/s |
| v4 | measured curve | 316 | 374 | 688 | 0.703 | 8.42 / 8.42 m/s |

75 and 37 fewer unsafe runs than v4. Two of v5's 4,640 measured-curve runs did not finish in the run without item 10
(4,638 scored); with it all 4,640 finished, with the same counts. Progress is
lower than v4's, and the flat dash's mean speed fell from 6.02 to 5.91 m/s on the simulator motors (6.67 to 6.38 on the
measured curve); the cause is not isolated. Rows where v5 is worse: `stairs_2ms_slick_heavy` 7/16 unsafe on the
measured curve (v4 3/16; simulator motors 6/16 for both) and `holdout_10cm_steps_at_speed` 9/16 on the measured curve
(v4 5/16).

**Gate** (the realistic back-tester: the organisers' physics, 0.5 ms RK4; Mahony attitude kp 0.5; the hardware
sensor-noise file; 5 ms delays; the measured leg-actuator curve; 1 s standing, then 21 s at the command; one seed).
Mean forward speed over the second half, sideways offset at 100 m, largest heading error, largest roll, lowest knee
height:

| cmd | friction 1.0 | friction 0.5 |
|---|---|---|
| 1 | 1.26 m/s, -1.33 m, 5.4°, 1.0°, 0.212 m | 1.25 m/s, -0.60 m, 3.0°, 1.8°, 0.200 m |
| 2 | 2.05, +0.82, 2.8, 1.4, 0.236 | 2.13, -0.85, 2.6, 0.8, 0.234 |
| 3 | 2.74, -0.18, 2.5, 1.2, 0.236 | 2.88, -0.33, 1.3, 0.7, 0.236 |
| 4 | 4.12, +3.13, 7.1, 4.9, 0.124 | 4.30, -0.18, 1.3, 5.4, 0.126 |
| 5 | 5.36, +3.90, 5.0, 5.5, 0.158 | 5.56, +3.15, 7.0, 5.9, 0.148 |
| 6 | 5.93, -2.78, 2.4, 6.5, 0.157 | 6.59, -1.31, 2.5, 7.7, 0.160 |
| 7 | 6.51, -3.83, 4.0, 9.2, 0.153 | 7.50, -4.53, 5.4, 9.3, 0.154 |
| 8 | 8.24, -6.46, 6.6, 20.5, 0.113 | 8.43, +2.27, 19.3, 17.7, 0.094 |
| 9 | 8.11, -1.24, 20.3, 20.5, 0.131 | 7.71, +5.05, 4.0, 17.2, 0.101 |

Starts and brakes on the same setup (largest nose-down pitch / lowest knee height; none falls or self-collides): start
to 8.5 m/s 7.8° / 0.126 m, start to 4 m/s 7.6° / 0.131 m, brake from 8.5 10.6° / 0.108 m, from 6 6.8° / 0.155 m,
from 3 0.1° / 0.181 m. The 14 cm pothole at commands 1 and 2: out after 4.9 s and 5.1 s. v4 was not run on this gate. Every gate
number is the same with and without the steep-climb block (item 10).

**Heading at speed** (the robust and sprint nets' heading filter as trained; perfect sensors, the back-tester's
default physics, final heading error on the 8.5 m/s dash):

| motors | v4 | v5 robust / sprint nets |
|---|---|---|
| simulator | -9.8° | +2.6° |
| measured curve | -26.4° | +2.4° |

**Realistic suite** (identical with and without the steep-climb block, item 10, case by case) (21 cases: flat dashes with 0 and 5 kg, grass, marble, wet
patches, grip drop, roots, ±5° slopes, cross slope; the organisers' physics, the measured leg-actuator curve, Mahony
attitude kp 0.5, the hardware sensor-noise file, 5 ms action delays):

| policy | safe cases | flat 8.5 dash: 100 m | flat dash best 2 s | mean best 2 s over the 16 dashes |
|---|---|---|---|---|
| **v5** | 19 / 21 | 14.74 s | 8.74 m/s | 7.43 m/s |
| v4 | 18 / 21 | 19.25 s | 7.89 m/s | 6.67 m/s |

**Drift over 100 m from a standing start** (identical with and without the steep-climb block; the realistic suite's cases and sensing, each starting with the robot
standing still before the command; flat 8.5 dash, sideways offset and heading at the finish line, seeds 42 / 43):

| policy | 100 m | sideways offset | heading | safe cases |
|---|---|---|---|---|
| **v5** | 16.05 / 16.30 s | -1.0 / -6.9 m | +4.9° / -2.7° | 21 / 21, 21 / 21 |
| v4 | 21.17 / 21.47 s | -7.9 / -9.7 m | -11.4° / -12.1° | 20 / 21, 21 / 21 |

**Steep ramps** (the uphill cases of `realism_backtest/cases/slope_push.json`: 12 s from standing on the ramp, the realistic
sensing and motors of the gate; mean forward speed over the run, m/s, negative = slid back). Before = without item 10.

| ramp, command | before | v5 |
|---|---|---|
| 15° at 1 / 3 m/s | 0.88 / 2.40 | 2.55 / 2.40 |
| 20° at 1 / 3 m/s | 0.56 / 1.50 | 2.10 / 2.11 |
| 20° at 1 m/s with 5 / 10 kg | 0.70 / 0.79 | 1.97 / 1.84 |
| 25° at 1 / 3 m/s | -0.52 / -0.43 | 1.62 / -0.43 |
| 25° at 1 m/s with 5 / 10 kg | -0.46 / -0.41 | 1.47 / 1.33 |
| 25° at 1 m/s, low grip | -4.15 | -4.14 |
| 30° at 1 m/s | -0.97 | 0.59, **falls** (tilt over 70°) |

Downhill is unchanged: the block acts only uphill. **Stairs** (the arena's five stair and step scenarios, 16 runs each,
seeds 42 and 43, measured curve): 0 falls and 19 unsafe runs of 80 with and without item 10 (the first version of the
block, without the stairs guard: 32 falls). Neither climbs the stairs: both stop at the first steps.

## Known limitations
- **Steep ramps:** tested only starting on the ramp, not driving onto one from flat ground. A 30° ramp at 1 m/s falls
  (before item 10 it slid back down); 25° at 3 m/s and 25° on low grip still slide back.
- **Stairs are not climbed:** the robot stops at the first steps of 10 cm stairs, as before.
- **Drift at 8-9 m/s.** Under realistic sensor noise the gyro's z-bias random walk is not observable at speed; the gate
  shows -6.5 m (cmd 8, friction 1.0) and +5.1 m (cmd 9, friction 0.5) at 100 m. The heading hold is off above
  7.25 m/s, where Stride's nets hold heading themselves.
- **Roll at a sprint:** 17-21° at commands 8-9 on the gate, with heading errors up to 20°.
- **Speed tracking:** commands 6-7 give 5.93 / 6.51 m/s at friction 1.0 and overshoot to 6.59 / 7.50 m/s at friction 0.5.
- **Lower arena progress** than v4 (0.644 against 0.685 on the simulator motors).
- **Stairs and steps on the measured curve:** more unsafe runs than v4 on `stairs_2ms_slick_heavy` and
  `holdout_10cm_steps_at_speed`.
- **The estimator only runs at a sprint.** Below 7 m/s the networks see the attitude filter's tilt, corrected for the
  calibrated gyro bias.
- **Gyro calibration needs a stand.** The bias is learned only while standing still with a zero command; a robot that
  starts moving at once runs on the uncorrected gyro.
- **The torque backstop is wide** (one plateau beyond the measured curve); torque spikes inside that window still reach
  the actuators.
- **Reverse is driven by the gallop,** which trained only down to -0.5 m/s.
- **The hole escape** gets out of the 14 cm pothole (gate above). v4's did not get out of the 20 and 24 cm ones; v5 was
  not tested on them.
- **Replacing a network** needs `policy/eqcheck.py` rerun, because the lazy ticks copy each network's heading filter
  (`policy/README.md`, "Lazy ticks"). The difference it prints should stay at the precision level (about 1e-3).
- **Sim only.** Nothing here has run on the real robot.

## Checksums (sha256)
- `final.pt`: `022c613c574425569f0b098267387d9b17143616bda3aedcd328b1747e17a71d`. `python -I policy/build.py <out> --check submission/final.pt` rebuilds it from `policy/nets/` with max action difference 0 over 3,072 stateful steps.
- `final_weights.pt`: `1070071e46c63f32ad1e22ffa9ffe1f9bf6f30057c349ac72193b83221713d17`, the gallop's raw checkpoint (`gallop_chain/stages/17_tracking_knee_floor_exported_gallop`, `model_600`). `agent.yaml` is that stage's own.
