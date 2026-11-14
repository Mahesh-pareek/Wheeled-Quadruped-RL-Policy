# stride_realism: PR #17 without the 3 m/s recovery hold, with a sprint actor trained for realistic sensing

`submission/final.pt` is PR #17's F2 router v3 (head `b61dcc2`) with three changes inside Stride's traction policy:

1. **Recovery hold off** (`recovery_confidence_threshold` 0.35 -> 0). In PR #17, a request above 7 m/s with low
   filtered sprint confidence for 10 ticks locks the robot at 3 m/s for 3 s, again and again. Under realistic
   sensing (Mahony attitude, sensor noise, 5 ms delay) the confidence is always low, so PR #17 spends most of a
   full-stick run at 3 m/s. **This one change gives the whole realistic-sensing gain below** (see "Where the gain comes from").
2. **Sprint gate lowered** (`threshold` 0.9 -> 0.7). Under realistic sensing the classifiers still almost never pass
   0.7, so the sprint stays off there. With ideal-ish sensing they pass it more often than at 0.9.
3. **Sprint actor replaced** by `it29_n` model_2300: PR #14's selected_sprint actor (model_400) fine-tuned for
   1900 iterations with an IMU-filtered tilt, gyro bias, command delay, sub-step sensor delay, mixed surfaces and
   payload (chain below). It drives only where the gate lets the sprint in.

Unchanged: the slow net, the router, the input clip, the other four Stride actors, the sprint adapter, the tilt /
body-rate / orientation-innovation guard and the deploy contract. With the three changes undone, the built file acts
exactly like PR #17's (`build.py` checks it: max action difference 0.0).

Why not open the gate fully (threshold 0)? Then the new actor sprints under realistic sensing as well: 6.15 / 6.26 /
6.12 on the realistic suite with h m2199 (n m2300: 6.22 on seed 42, and 21 / 21 safe on the harsh preset). But on the
18 PR #17 arena cases that ask for more than 7 m/s, it had 18 unsafe runs of 144 against PR #17's 7, mostly sprinting
into the vhard10 rubble run (6 / 8). PR #17's classifiers do their job on rubble; they were trained on ideal sensing
only. Retraining them on realistic sensing is the way to get the sprint back safely (not done here).

## Training chain (all on the cluster's debug queue, 29 min links, 1024 envs)
Code: PR #17's `stride_v3_training/` overlay plus the files in `training/` (four changed task files, the it28
runner, the it29 launch scripts and self-check). `training/runs/<run>/source_snapshot/` is the exact task code each
link trained with; `training/iterations/stride_control/` is the last link's (n1).

| link | run folder (`training/runs/`) | starts from | iterations | what changes |
|---|---|---|---|---|
| b1 | `2026-11-14_00-39-52_it29_b` | PR #14 `selected_sprint/model_400` (warm start) | 0 -> 625 | flat ground; IMU-filtered tilt, gyro bias, 0-10 ms command delay |
| c1 | `2026-11-14_01-54-27_it29_c` | b1 `model_625` (`training/ckpts/it29_b_model_625.pt`) | 625 -> 1199 | + mixed surfaces at level 0.4, exploration std reset to 0.15 |
| c2 | `2026-11-14_02-14-30_it29_c` | c1 `model_1199` | 1199 -> 1799 | mixed surfaces level 0.7 |
| h1 | `2026-11-14_05-47-18_it29_h` | c2 `model_1799` (`training/ckpts/it29_c_model_1799.pt`) | 1799 -> 2199 | + rigid payload in 35% of episodes |
| **n1** | `2026-11-14_13-09-40_it29_n` | h1 `model_2199` (`training/ckpts/it29_h_model_2199.pt`) | 2199 -> **2300** | + sub-step sensor delay, 0-10 ms (`STRIDE_OBS_DELAY=0.5`) |

Every link after b1 resumes (`--resume`), so the behaviour anchor (weight 0.02) stays PR #14's model_400 throughout.
`submission/final_weights.pt` is n1's `model_2300.pt` (sha256 `11da17ea…d379`); n1 ran to 2599, 2300 was picked.

### Exact settings
Common to every link (PR #14's selected_sprint recipe, unchanged; `training/iterations/it29_realism/hpc/launch_it29.sh`):
```
STRIDE_LEG_STD=0.15 STRIDE_WHEEL_STD=0.15 STRIDE_YAW_RATE=1 STRIDE_SPEED_CAP=9.5 STRIDE_PROGRESS=10.0 STRIDE_ANCHOR=0.02
STRIDE_DEFAULT_POSE=1 STRIDE_SIM_DT=0.0025 STRIDE_DECIMATION=8 STRIDE_STRAIGHT_LANES=18 STRIDE_CLEARANCE_WEIGHT=200
STRIDE_HEADING_TAU=20 STRIDE_SAVE_INTERVAL=25 STRIDE_IMPRATIO=100 STRIDE_SYMMETRY=0.1 STRIDE_FAST_BAND=0.5 STRIDE_LR=0.00008
STRIDE_PROFILE=fast STRIDE_PAYLOAD=rigid STRIDE_ENTROPY=0.0005 XT28_DYN_COEF=0
PPO: 24 steps/env, 3 epochs x 4 minibatches, lr 8e-5 (adaptive, desired KL 0.005), clip 0.1, gamma 0.99, lambda 0.95
```
Realism knobs (it29; all links):

| knob | value | meaning |
|---|---|---|
| `STRIDE_IMU_TAU` | `0.3:2` | the actor's tilt passes a complementary attitude filter (time constant drawn per episode, 0.3-2 s), so it leans under acceleration like a real IMU estimate; the critic keeps the true tilt |
| `STRIDE_IMU_EXACT` | `0.3` | 30% of episodes keep the exact tilt |
| `STRIDE_GYRO_BIAS` | `0.02` | constant per-episode gyro bias, uniform +-0.02 rad/s per axis |
| `STRIDE_TRAIN_DELAY` | `4` | 0-4 physics steps (0-10 ms) of command delay on every actuator, wheels included |
| `STRIDE_OBS_DELAY` | `0.5` (n1 only) | sub-step sensor delay: the actor's gyro, tilt, joint position and joint velocity read `(1 - f) * now + f * previous policy step`, f drawn per episode in [0, 0.5] (0-10 ms at 20 ms steps). mjlab's own observation delay only shifts whole policy steps |

Per link:

| link | `STRIDE_SURFACES` | `STRIDE_SURF_LEVEL` | `STRIDE_RESET_STD` | `STRIDE_NOMINAL_FRACTION` | `TOTAL_ITER` |
|---|---|---|---|---|---|
| b1 | none | - | - | 1.0 (no payload) | 2000 (stopped by the 29 min limit at 625) |
| c1 | mixed | 0.4 | 1 | 1.0 | 1200 |
| c2 | mixed | 0.7 | 1 | 1.0 | 1800 |
| h1 | mixed | 0.7 | 1 | **0.65** (35% of episodes carry the payload) | 2200 |
| n1 | mixed | 0.7 | 1 | 0.65 | 2600 (+ `STRIDE_OBS_DELAY=0.5`) |

`mixed` at level L: a (1 - 0.4 L) / 0.4 L split of flat and height-field rough ground (bumps 5 to 5 + 20 L mm), and a
wheel surface drawn per reset: ice in 30 L % of resets (grip 0.05 + 0.25 (1 - L) + up to 0.13), sand in 30 L %
(0.4-0.65), dry otherwise (0.7-1.0). Payload = PR #14's rigid payload event: 0-5 kg (half of the payload episodes
at the full 5 kg), centre of mass up to +-0.07 m off-centre, 0.14 m above the base.
`STRIDE_RESET_STD=1` sets the exploration std back to 0.15 at each link (the entropy bonus let it creep to 0.29).

Launch n1, from the iteration root on the login node (with h1's `model_2199.pt` copied into a fresh `<timestamp>_it29_n` run folder): `TOTAL_ITER=2600 EXTRA="STRIDE_SURFACES=mixed STRIDE_SURF_LEVEL=0.7 STRIDE_NOMINAL_FRACTION=0.65" bash scripts/hpc_iter/launch_it29.sh n`
(`chunk_it28.pbs` resumes the newest `model_N.pt` of the run). IMU-filter and sensor-delay self-check: `python -m iterations.it29_realism.test_imu`.

## Build
```
python -I stride_realism/build/build.py <PR #17 submission/final.pt> submission/final_weights.pt /tmp/out 0.7
```
PR #17's `final.pt` is the input (the copy in this branch's history at `b61dcc2`, before this PR's commit).

## Evaluation
PR #22's backtester (branch `backtester/version-3`, commit `4cca37f`) at the organisers' physics: 0.5 ms, RK4,
impratio 100. `PR22=<checkout> bash stride_realism/eval/run22.sh submission/final.pt submission/deploy.yaml <tag> real hard rob ideal ideal21 battery arena`.

| preset | settings |
|---|---|
| **real** | Mahony attitude estimator (kp 0.5), 5 ms leg and wheel command delay, PR #22's hardware sensor model (`sensors_hardware.json`), fall on roll/pitch or tilt (`--fall-rule either`) |
| hard | 10 ms leg and wheel delay, 5 ms observation delay, Mahony kp 1.0, same sensors |
| rob | real, in robustness mode with 2 trials per case: payload 0-5 kg with CoM offsets, friction 0.8-1.1, actuator strength 0.85-1.0 (cases without their own `randomize` block get these defaults) |
| ideal | no sensor model, no delay; suite `ideal` (4 envelope cases) |
| **ideal21** | the 21 `real` cases with no sensor model and no delay (organiser-ideal sensing) |
| **battery** | the organisers' 92-case battery from PR #22 (`backtester/examples/organisers_battery.json`), no sensor model or delay; commands up to 3 m/s |
| arena | `eval/suites/arena_fast.json`: the 18 PR #17 arena cases that command above 7 m/s, stress mode (8 randomized trials each: payload, friction 0.35-1.25, sensor noise as each case defines), no delay |

Suite `real` (21 cases, all at an 8.5 m/s full stick unless named): flat dash 0 / 5 kg, grass and marble under the
realistic sensing envelope (4), and 17 holdout cases (grass 0 / 5 kg, tussock, marble 0 / 5 kg, wet patches, grip drop,
3 / 6 cm roots, 10 cm curb at 3 and 5 m/s, +-5 deg slopes, 5 deg cross slope, full stops on grass and marble, lane change
at 7 m/s). **Score = mean achieved forward speed over the 21 cases, an unsafe case (fall or self-collision) counting as
0.** Seeds 42, 1, 2. `eval/results/*/summary.csv` holds every case.

## Results: PR #17 head (`b61dcc2`) vs this PR, same harness, same machine

| preset | PR #17 | **this PR** |
|---|---|---|
| **real**, seeds 42 / 1 / 2 | 4.72 / 4.66 / 4.67 (mean **4.68**), 63 / 63 safe | 5.89 / 5.78 / 5.73 (mean **5.80**), 63 / 63 safe |
| rob (42 randomized runs) | 4.63, 42 / 42 safe | **5.49**, 42 / 42 safe |
| hard, seed 42 | 4.13, 20 / 21 safe (tussock self-collides) | **4.99**, 19 / 21 safe (2 self-collisions) |
| **ideal21** (organiser-ideal sensing, 21 cases) | 5.65, 21 / 21 safe | **5.96**, 21 / 21 safe |
| ideal (4 envelope cases) | 6.12 | **6.52** |
| **battery** (organisers' 92 cases, up to 3 m/s) | running at the time of writing; PR #17's previous head `156a29b` (same router, no input clip): 92 / 92 safe, missions flat 13 / 26, pose 15 / 15, terrain 27 / 51 | 92 / 92 safe, 0 falls; missions: flat 12 / 26, pose 15 / 15, terrain 21 / 51 |
| arena (18 cases > 7 m/s x 8 trials, stress) | 7 unsafe / 144 (4 falls), mean 4.10 m/s | **5 unsafe / 144 (4 falls), mean 4.48 m/s** |

Score = mean forward speed (unsafe = 0); no falls on any `real`, `rob`, `hard` or `ideal21` run, every unsafe case is a
self-collision. Per case (realistic: mean of the 3 seeds; ideal = `ideal21`, seed 42; the faster one in bold when the gap
is 0.05 m/s or more):

| case | realistic: PR #17 | realistic: this | ideal: PR #17 | ideal: this | ideal 100 m (s): PR #17 / this |
|---|---|---|---|---|---|
| dash_8.5_0kg (envelope) | 5.44 | **6.51** | **7.35** | 6.72 | 13.52 / 14.83 |
| dash_8.5_5kg (envelope) | 5.22 | **6.13** | **6.52** | 6.35 | 15.29 / 15.72 |
| grass_dash_0kg (envelope) | 4.89 | **6.46** | **7.27** | 6.18 | 13.68 / 16.15 |
| marble_dash_0kg (envelope) | 4.66 | **5.47** | 5.07 | **6.08** | 19.68 / 16.40 |
| grass_dash_0kg | 4.89 | **6.46** | **6.93** | 6.84 | 14.38 / 14.59 |
| grass_dash_5kg | 5.38 | **6.24** | 5.23 | **6.14** | 19.10 / 16.27 |
| tussock_dash_0kg | 4.63 | **5.84** | 5.53 | **6.67** | 18.06 / 14.95 |
| marble_dash_0kg | 4.60 | **5.38** | 5.94 | **6.39** | 16.79 / 15.62 |
| marble_dash_5kg | 4.11 | **4.84** | 5.57 | **6.22** | 17.93 / 16.05 |
| wet_patches_dash_0kg | 4.84 | **6.35** | 5.66 | **6.83** | 17.62 / 14.62 |
| grip_drop_dash_0kg | 5.38 | **6.43** | **7.41** | 6.73 | 13.42 / 14.83 |
| root_3cm_dash_0kg | 5.46 | **6.52** | **7.33** | 6.71 | 13.56 / 14.86 |
| root_6cm_dash_0kg | 5.47 | **6.49** | 6.02 | **6.72** | 16.55 / 14.84 |
| curb_10cm_3mps | 2.91 | 2.91 | 2.90 | 2.90 | - / - |
| curb_10cm_5mps | 3.51 | 3.51 | 3.83 | 3.83 | - / - |
| slope_-5_dash_0kg | 6.26 | **6.90** | 6.31 | **7.32** | 15.88 / 13.69 |
| slope_+5_dash_0kg | 4.32 | **5.50** | 3.83 | **5.25** | 26.15 / 19.11 |
| cross_slope_5_dash_0kg | 5.43 | **6.30** | 6.59 | 6.61 | 15.13 / 15.08 |
| grass_full_stop | 2.97 | **6.39** | 4.18 | 4.20 | - / - |
| marble_full_stop | 2.90 | **5.08** | 3.51 | **4.14** | - / - |
| lane_change_7 | 5.06 | **6.06** | 5.60 | **6.43** | - / - |

### Where the gain comes from
Under realistic sensing the shipped file gives the same result as **PR #17 with only the recovery hold switched off**
(`pr17_rec0`: 5.89 on seed 42, every case identical except grass 5 kg within 0.04 m/s; `pr17_rec0_g07` likewise). At gate
0.7 the sprint still almost never engages under realistic sensing, so the new actor does not drive there: the
realistic-sensing gain is all from removing the 3 m/s hold (grass / marble full stops +3.4 / +2.2 m/s, every dash +0.6 to
+1.6 m/s). The new actor shows under ideal sensing, where the gate admits the sprint: faster than PR #17 on rough and
low-grip ground, payload and slopes (tussock 14.95 vs 18.06 s, marble 5 kg 16.05 vs 17.93 s, +5 deg 19.11 vs 26.15 s),
**slower on flat and smooth ground** (flat dash 14.83 vs 13.52 s, grass envelope 16.15 vs 13.68 s, grip drop and 3 cm roots
about 1.4 s slower): the mixed-surface training cost about 0.6 m/s of flat top speed.

With the gate fully open (threshold 0) the realism-trained actor sprints under realistic sensing too: realistic 6.15 /
6.26 / 6.12 (h m2199), harsh preset 21 / 21 safe (n m2300) - but arena unsafe runs rise from 7 to 18 / 144 (vhard10 rubble
at 8.5 m/s 6 / 8, a yaw-step sprint 3 / 8). That trade was not taken. Next step for more realistic speed: retrain the
sprint-confidence classifiers on realistic sensing, so the gate can admit the sprint on clean ground and still reject rubble.

Arena detail: PR #17's unsafe runs are mid_brake85_2_shoves 4, vhard10 rubble 2, hard0_full8 1; this PR's are
mid_brake85_2_shoves 4, hard0_full8 1 (`python3 -I stride_realism/eval/arena.py <results dir>`).

Not run: PR #17's arena levels other than the cases above 7 m/s, the scorecard, and videos. The organisers' battery
completes fewer missions than PR #17's previous head (see the table); the comparison with PR #17's current head is pending.
