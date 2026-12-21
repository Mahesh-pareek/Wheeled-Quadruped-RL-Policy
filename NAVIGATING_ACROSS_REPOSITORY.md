# Navigating across the repository

Where everything is, what it is for, and which folder to open for a given question. Paths are from the repo root. This
describes version 10, the build in `final.pt`.

## Start here

| I want to… | Open |
|---|---|
| use the policy | `submission/final.pt` (TorchScript) with `submission/deploy.yaml`; what it is and cannot do: `submission/MODEL_CARD.md` |
| see how the policy is put together | `final_policy/README.md` (the tree of networks and switches), `final_policy/tree.py` (every number in `SETTINGS`), `final_policy/trot_gallop.json` (version 10's settings) |
| rebuild `final.pt` and check it | `python -I final_policy/build.py /tmp/out --check submission/final.pt` (prints the largest action difference, 0) |
| know where a network was trained | [What `final.pt` is made of](#what-finalpt-is-made-of) below, then the training folder it names |
| see the training logs | `logs/training/` (TensorBoard event files and console output; [`logs/README.md`](logs/README.md)); each stage folder's `training_log.csv` |
| test a policy | `testers/backtester/` (real sensing and motors, safety suites), `drivelab_simulator/` (interactive test bench), `docs/testing/` (what the tests measure) |
| see how the wheels were limited to 35 rad/s | [`TRANSITIONING.md`](TRANSITIONING.md), then [`wheel_limit_chain/README.md`](wheel_limit_chain/README.md) |
| retrain a stage | its folder's `README.md` or `STAGE.md`: parent checkpoint, exact settings, changed code, command |
| look up an experiment name (`it10_heading`, `it17_a`, `v6w5`, …) | [Names](#names) below |
| find a file that seems missing | `COPIES.tsv` and `NEAR_COPIES.tsv`; `bash scripts/restore_copies.sh [folder]` puts copies back ([below](#files-that-seem-to-be-missing)) |

## What `final.pt` is made of

```mermaid
flowchart TB

  %% ---------- top row: input and wrappers, left to right ----------
  subgraph S1["1 - Input"]
    IN["o_t in R^360<br/>6-frame history<br/>c_t = (vx, vy, wz) + pose"]
  end

  subgraph S2["2 - Wrappers, outside in, 50 Hz"]
    direction LR
    RISE["RiseRamp<br/>2.5 m/s2 to 3 m/s, hold 0.5 s,<br/>1.0 m/s2 to 6, 3.5 m/s2 above"]
    TILT["TiltFix<br/>GRU tilt estimate<br/>6.0-6.25 m/s"]
    GYRO["GyroCal<br/>gyro bias,<br/>tilt kp 0.5"]
    UNST["Unstick<br/>hole escape<br/>with the shove net*"]
    HEAD["HeadHold<br/>heading + lateral,<br/>up to 6.125 m/s"]
    SB["SpeedBands<br/>band speed s_t, slope,<br/>heavy-load flag"]
    RISE --> TILT --> GYRO --> UNST --> HEAD --> SB
  end

  IN --> RISE

  %% ---------- outer path ----------
  subgraph S3["3 - Outer path"]
    OUTER["BrakeRamp 6 m/s2 - InputClip - SlowOrFast<br/>slow nets below 3.05 m/s, fast path above 3.5 m/s;<br/>reverse and pose always the fast path"]
  end

  %% ---------- middle band ----------
  subgraph S5["5 - Middle band"]
    MID["trot-gallop net<br/>2.8 to 6.5 m/s<br/>trots, gallops from about 6 m/s"]
  end

  SB -->|"outer: s below 2.8 or s at least 6.5<br/>hand-back 2.6 / 6.25, heavy load hands up"| OUTER
  SB -->|"2.8 to 6.5 m/s, brake ramp 2.5 m/s2"| MID

  %% ---------- slow nets ----------
  subgraph S4["4 - Slow nets"]
    direction LR
    CALM["calm"]
    SHOVE["shove*"]
    LATCH["disturbance score d_t, latch<br/>shove while yaw-rate error or roll rate is high;<br/>cleared while idle and in ramped brakes"]
    CALM --> LATCH
    SHOVE --> LATCH
  end

  %% ---------- fast path ----------
  subgraph S6["6 - Fast path, Stride v3 arbitration"]
    direction LR
    NOM["nominal<br/>(the gallop net)"]
    ROB["robust"]
    GRIP["grip x3"]
    SPR["sprint"]
    REC["recovery"]
    ARB["smooth-step arbitration in c_x: nominal to robust over 6.0-6.25 m/s, robust to sprint<br/>over 7-7.5 m/s; reverse and pose stay on nominal; grip caps robust at 5.5 m/s;<br/>tilt, rate and gravity-innovation guards select recovery above 6 m/s"]
    NOM --> ARB
    ROB --> ARB
    GRIP -.-> ARB
    SPR --> ARB
    REC --> ARB
  end

  OUTER -->|"s below 3.05"| CALM
  OUTER -->|"s below 3.05"| SHOVE
  OUTER -->|"s at least 3.5"| NOM

  %% ---------- output ----------
  subgraph S7["7 - Output"]
    direction LR
    XF["crossfades<br/>0.2 s"]
    CLAMP["Clamp<br/>measured motor<br/>curve + one plateau"]
    OUT["12 leg targets<br/>4 wheel speeds<br/>(clipped to 33 rad/s<br/>by deploy.yaml)"]
    NOTE["* one set of weights:<br/>Unstick's escape net is the shove net"]
    XF --> CLAMP --> OUT
  end

  LATCH --> XF
  ARB --> XF
  MID --> XF

  %% ---------- colours: blue PPO actors, orange supervised, white rules, green Clamp ----------
  classDef ppo fill:#dbe8f7,stroke:#1f3b5c,color:#000000
  classDef sup fill:#fbe0d0,stroke:#7a3b12,color:#000000
  classDef rule fill:#ffffff,stroke:#000000,color:#000000
  classDef clamp fill:#ffffff,stroke:#2e7d32,stroke-width:3px,color:#000000
  classDef note fill:#ffffff,stroke:#ffffff,color:#666666
  classDef io fill:#ffffff,stroke:#999999,stroke-dasharray:3 3,color:#000000

  class CALM,SHOVE,MID,NOM,ROB,SPR,REC ppo
  class TILT,GRIP sup
  class RISE,GYRO,UNST,HEAD,SB,OUTER,LATCH,ARB,XF rule
  class CLAMP clamp
  class IN,OUT io
  class NOTE note
```

Blue: networks trained with reinforcement learning; orange: supervised networks; white: switching rules (no trained
weights); green: the torque clamp. The same tree as text:

```
final.pt
└─ Clamp: torque backstop on the measured actuator curve (wheel targets clipped to +-33 rad/s by deploy.yaml) ... final_policy/blocks.py
   └─ RiseRamp: a rising command climbs at 2.5 m/s^2 to 3 m/s, holds 0.5 s, 1.0 m/s^2 to 6 m/s, 3.5 m/s^2 above
      └─ TiltFix: learned tilt estimate in place of the filter's, 6.0-6.25 m/s ...... final_policy/nets/tilt_est.pt
         └─ GyroCal: gyro bias learned while standing; filter tilt corrected
            └─ Unstick (hole escape, charges with the shove net)
               └─ HeadHold: heading + sideways hold on the turn command
                  └─ SpeedBands (bands by forward speed; settings in final_policy/trot_gallop.json)
                     ├─ below 2.8 m/s: slow networks
                     │  ├─ calm .................................. final_policy/nets/slow_rolling_below_3_ms.pt
                     │  └─ shove (only while the gyro reports one) final_policy/nets/slow_shove_recovery_below_3_ms.pt
                     ├─ 2.8-6.5 m/s: middle band, one net (trots, gallops from ~6 m/s)
                     │  └─ both command slots ..................... final_policy/nets/trot_gallop_2p8_to_6p5_ms.pt
                     └─ above 6.5 m/s, reverse, pose, heavy-load hand-up: Stride branch
                        ├─ nominal (reverse, pose, below its terrain band) final_policy/nets/gallop_3_to_6p5_ms.pt
                        ├─ robust ................................ final_policy/nets/stride_robust_6_to_6p25_ms.pt
                        ├─ sprint (blended in over 7-7.5 m/s) .... final_policy/nets/stride_sprint_above_6p25_ms.pt
                        ├─ recovery (while the sprint guard trips) final_policy/nets/stride_recovery.pt
                        └─ grip classifiers ...................... final_policy/nets/stride_grip_{0,1,2}.pt
```
The switching rules hold no trained weights; they are all in `final_policy/blocks.py`. `final_policy/nets/` also holds
`gallop_recovery_4p75_to_5p5_ms.pt`, which version 10 does not use (its slot holds the trot-gallop net); it is kept so the version 9
layout still builds (`trot_gallop.json` emptied to `{}`); its wheel-limit training is not stored because version 10 does not use it.

| network file | trained in |
|---|---|
| `trot_gallop_2p8_to_6p5_ms.pt` | `trot_gallop_chain/stages/01_…` to `08_…`, then `09b_…` to `13_…`, `14_trot_gallop_handup_bank_round1/` (checkpoint 99; also `submission/final_weights.pt`) |
| `slow_rolling_below_3_ms.pt`, `slow_shove_recovery_below_3_ms.pt` | `multi_net_policy_training/slow_net_sideways/` stages 12 and 13, then round 3 of `wheel_limit_chain/` |
| `gallop_3_to_6p5_ms.pt` | `gallop_chain/stages/` (01-18), then rounds 3 to 5.1 of `wheel_limit_chain/` |
| `stride_robust_6_to_6p25_ms.pt` | `multi_net_policy_training/gallop_robust/`, then rounds 3 to 5.1 of `wheel_limit_chain/` |
| `stride_sprint_above_6p25_ms.pt` | `multi_net_policy_training/gallop_sprint/`, then rounds 3 to 5.1 of `wheel_limit_chain/` |
| `stride_recovery.pt`, `stride_grip_*.pt` | `multi_net_policy_training/stride_v3/` (`lineage/`, `stride_v3_release/`) |
| `tilt_est.pt` | `multi_net_policy_training/tilt_estimator/` |

## Top-level folders

| path | what it is |
|---|---|
| `submission/` | the starter code's submission layout: `final.pt`, `final_weights.pt` (the middle-band trot-gallop net's raw checkpoint), `deploy.yaml`, `agent.yaml`, `MODEL_CARD.md`, `load_low_latency.py` |
| `final_policy/` | the policy's source: `nets/` (each network once), `blocks.py` (switching), `tree.py` (layout and settings), `trot_gallop.json` (version 10's settings), `build.py` (rebuild and check), `clamp_consts.py` / `.json` (the measured actuator curve), `eqcheck.py` (same-actions check and latency), `training/` (an earlier shove net, no longer in `final.pt`; kept because the tilt estimator's data policies used it) ([`README.md`](final_policy/README.md)) |
| `trot_gallop_chain/` | how the middle-band trot-gallop net (and the previous build's trot and gallop) were trained: `code/` (the chain's own code), `stages/01_…` to `14_…` (each with `STAGE.md`, from 04 `params/`, and `changed_code/` where the stage changed code), `eval/` (the chain's test suites) ([`README.md`](trot_gallop_chain/README.md)) |
| `gallop_chain/` | how the 3-6.5 m/s gallop was trained: `stages/01_…` to `19_…`, `sideways_retrain/` (the sideways-tracking code of stages 04-18), `legs_only_trainer/` (stages 01-03) ([`README.md`](gallop_chain/README.md)) |
| `wheel_limit_chain/` | the networks fine-tuned so on-ground wheel speed stays at or below 35 rad/s: `stages/<network>/` with round folders `1_round3_wheel_clip34/`, `2_round4_wheel_clip33/`, `3_round4p1_self_collision_x1p5/`, `4_round5p1_handover/`; `code/` (each training tree's own files, with a manifest; `code/round5p1_handover/`), `tools/` (`build_tree.py`, `restore_params.py`, export records) ([`README.md`](wheel_limit_chain/README.md)) |
| `multi_net_policy_training/` | how the slow nets, Stride v3, the robust and sprint nets and the tilt estimator were trained; treat it as its own repo root for the commands in its documents ([below](#inside-multi_net_policy_training)) |
| `iterations/` | the first training experiments, one folder per iteration; later stages still train with their code, and saved `params/env.yaml` files import it as `iterations.<folder>.<module>` ([`README.md`](iterations/README.md)) |
| `testers/backtester/` | the back-tester with the robot's real sensing and motors (Mahony filter, delays, hardware noise, measured leg curve), its safety and yaw / lateral suites, scenes and run scripts ([`README.md`](testers/backtester/README.md)) |
| `testers/latency_tester/` | latency profiling of `final.pt` on a Raspberry Pi 4B class CPU ([`REPORT.md`](testers/latency_tester/REPORT.md)) |
| `drivelab_simulator/` | DriveLab: an interactive MuJoCo test bench for any `final.pt` (browser UI, test worlds, payloads, event and joint-limit recorder, short evaluation protocol in `evaluation/`); a tool only ([`README.md`](drivelab_simulator/README.md)) |
| `docs/testing/` | the testing documents: back-tester scope, velocity metrics, the scorecard and the simulator's assumptions ([`README.md`](docs/testing/README.md)) |
| `docs/GLOSSARY.md` | terms used across the documents |
| `logs/training/` | TensorBoard event files and console output of the training runs ([`logs/README.md`](logs/README.md)) |
| `report/` | the technical report, `report/<team_code>_technical_report.pdf` (end-term guidelines) |
| `presentation/` | the novelty presentation, `presentation/<team_code>_novelty_presentation.pdf` (end-term guidelines) |
| `scripts/` | starter scripts (training, evaluation, `sim2sim_mujoco_dhav1w.py`, `export_final.py`), `chain/chain_stage.sh` (the driver of the chain stages), `restore_copies.sh` |
| `xterra_loco/` | the starter code: robot model (`mjlab/assets/dhav1w/`), runner, task configs, rewards, terrains |
| `TRANSITIONING.md` | the move from 45 rad/s to 33-35 rad/s wheel speed: the constraint, every attempt in order and its result |
| `COPIES.tsv`, `NEAR_COPIES.tsv` | files stored once, and files stored as a patch against a shared file ([below](#files-that-seem-to-be-missing)) |
| `README.md` | this submission's overview |
| `docs/starter_code_README.md`, `xTerra Robotics.pdf`, `docs/wheel_legged_rl_research.md`, `TEST.md`, `LICENSE`, `licenses/` | the organisers' starter material: problem statement, reading list, contract |

## Inside `multi_net_policy_training/`

Its own copy of the code these networks trained with, because it and the gallop chain changed the same files in different
ways. Run its documented commands from inside it (`cd multi_net_policy_training`). ([`README.md`](multi_net_policy_training/README.md))

| path | what it is |
|---|---|
| `slow_net/` | code and recipes of the original slow-net lineage, five stages (checkpoints not stored); `rebuild_tree.sh <stage>` rebuilds stages 03-05's exact code and checks it against `TREE.sha256` ([`README.md`](multi_net_policy_training/slow_net/README.md)) |
| `slow_net_sideways/` | the slow nets' lineage: `slow_net/` re-run with sideways tracking, rolling up to 4 m/s, force shoves and low action noise; stage 12 is the calm net's parent, stage 13 the shove net's ([`README.md`](multi_net_policy_training/slow_net_sideways/README.md)) |
| `gallop_sprint/` | the sprint net's parent: Stride v3's sprint recipe from the sideways gallop, two stages and `code.patch` ([`README.md`](multi_net_policy_training/gallop_sprint/README.md)) |
| `gallop_robust/` | the robust net's parent: Stride v3's robust recipe from the sideways gallop, `model_599.pt`, `params/` and `STAGE.md` ([`README.md`](multi_net_policy_training/gallop_robust/README.md)) |
| `tilt_estimator/` | the tilt estimator: data collection scenarios (`imu_data_collection_scenarios/`), data policies, training, export and checkpoints ([`README.md`](multi_net_policy_training/tilt_estimator/README.md)) |
| `stride_v3/` | Stride v3's training and export code as an overlay on the starter code; `lineage/` (stages `01_…` to `07_…` and `grip_classifiers/`, with a flow chart and checkpoint table), `stride_v3_release/` (its release: model card, experts' settings) ([`README.md`](multi_net_policy_training/stride_v3/README.md)) |
| `testing_arena/` | the arena levels, scenes and scorer used to choose between candidates ([`README.md`](multi_net_policy_training/testing_arena/README.md)) |
| `iterations/`, `scripts/`, `xterra_loco/` | the code versions its training used ([`iterations/README.md`](multi_net_policy_training/iterations/README.md)) |

## Lineages

**Trot-gallop middle-band net** (`trot_gallop_chain/stages/`):
```
01_locked_legs_from_scratch → 02_free_wheels_leg_anchor → 03_wide_net_rolling_starts → 04_payload_shoves → 05_speed
→ 06_tracking_3_to_5 → 07_payload_more_often → 08_surfaces (model_299)
   ├→ 09a_trot_roll_lock_step_reward (model_50; the previous build's trot; low teacher of stages 12-14)
   └→ 09b_gait_schedule_sprint_teacher (model_299) → 10_gallop_handover_bank_starts (model_200) → 11_gallop_hip_band
      (model_100; the previous build's gallop) → 12_gallop_forward_tracking_low_teacher (model_150)
      → 13_gallop_tracking_low_band_5p5 (model_100) → 14_trot_gallop_handup_bank_round1
      (model_99 = submission/final_weights.pt, exported as final_policy/nets/trot_gallop_2p8_to_6p5_ms.pt)
```

**Gallop, 3-6.5 m/s** (`gallop_chain/stages/`), each stage warm-started from the one before:
```
01_bound_from_scratch → 02_bound_to_gallop → 03_yaw_tracking → 04_wheels_freed_heading_features
→ 05_hard_conditions_motor_limits → 06_sprint_tilt_calf_limits → 07_stiff_knee → 08_speed_cap_7_sideways_tracking
→ 09_calf_limits_and_anchor_removed → 10_physics_2p5ms → 11_physics_2p5ms_continued → 12_commands_up_to_8p5
→ 13_pushes_1p6_exported_gallop → 14_euler_yaw_rate_heading → 15_speed_terms → 16_mahony_tilt
→ 17_tracking_knee_floor_exported_gallop → 18_low_action_std_exported_gallop (parent of wheel_limit_chain's gallop)
18 → 19_gallop_band_recovery_exported_gallop_lo (parent of the gallop recovery net; its wheel-limit training is not stored because version 10 does not use it)
```
Stages 04-18 ran with sideways tracking (`gallop_chain/sideways_retrain/`).

**Slow nets** (`multi_net_policy_training/slow_net_sideways/`):
```
01_legs_only_mixed_terrain_joint_limits → 02_legs_only_no_veering → 03_wheels_freed_heading_hard_conditions
→ 04_sprint_tilt_calf_limits_stock_rewards → 05_fast_cap_and_cheetah_stages → 06_spike_thigh_clearance
→ 07_pushes_1p6_exported_slow_calm → 08_wheel_rolling_up_to_3 → 09_hip_tuck_exported_slow_calm
→ 10_rolling_up_to_4_exported_slow_calm
   ├→ 11_force_shoves_exported_slow_shove → 13_low_action_std_exported_slow_shove (→ slow_shove_recovery_below_3_ms.pt)
   └→ 12_low_action_std_exported_slow_calm (→ slow_rolling_below_3_ms.pt)
```
`multi_net_policy_training/slow_net/` holds the original lineage (01-05) whose code this re-ran.

**Sprint and robust nets:** gallop stage 13 → `multi_net_policy_training/gallop_sprint/01_sprint_from_sideways_gallop`
→ `02_sprint_longer_calf_free_exported_stride_sprint`; a gain-12 export of gallop stage 13 → `multi_net_policy_training/gallop_robust/`
(`model_599.pt`). Both then went through `wheel_limit_chain/`.

**Stride v3** (`multi_net_policy_training/stride_v3/`): the recovery and grip networks `final.pt` uses. The robust actor's
stages are in `lineage/` (from an it21 checkpoint, then mixed commands, control and terrain stages); the grip classifiers in
`lineage/grip_classifiers/`.

**Wheel-speed limit** (`wheel_limit_chain/stages/<network>/`; [`TRANSITIONING.md`](TRANSITIONING.md) has the background):
```
parents -> 1_round3_wheel_clip34 (all six networks, clip 34)
-> 2_round4_wheel_clip33 (both gallops and both Stride networks; clip 33)
-> 3_round4p1_self_collision_x1p5 (the same four, self-collision and clearance x1.5)
-> 4_round5p1_handover (hand-over training of the same four)
The two slow networks stop at round 3.
```
`gallop_recovery_4p75_to_5p5_ms` has no folder there: its wheel-limit training is not stored because version 10 does not use it.

## Names

Folders are named for what they hold. Older documents, logs and saved configs use the run names; this maps them.

| run name | folder |
|---|---|
| **Slow net** | |
| v5lim | `multi_net_policy_training/slow_net/01_legs_only_mixed_terrain_joint_limits/` |
| v6w5 | `multi_net_policy_training/slow_net/02_legs_only_no_veering/` |
| it21b (end of it10_sfw, it11_b, it16_c, it17_a, it18_f, it21_b) | `multi_net_policy_training/slow_net/03_wheels_heading_sprint_chain/` |
| spike600 | `multi_net_policy_training/slow_net/04_spike_thigh_clearance/` |
| spikepush600 | `multi_net_policy_training/slow_net/05_pushes_1p6_exported_slow_calm/` |
| sideways v5lim, v6w5, it11_b, it16_c, it21b, spike600, spikepush600, roll_v1, tuckB_v1 | `multi_net_policy_training/slow_net_sideways/01_…` to `09_…` |
| r4b, r4b_v1 | `multi_net_policy_training/slow_net_sideways/10_rolling_up_to_4_exported_slow_calm/` |
| ssA, ssA_v1 | `multi_net_policy_training/slow_net_sideways/11_force_shoves_exported_slow_shove/` |
| lsC_v1 | `multi_net_policy_training/slow_net_sideways/12_low_action_std_exported_slow_calm/` |
| lsS_v1 | `multi_net_policy_training/slow_net_sideways/13_low_action_std_exported_slow_shove/` |
| spikepush600_newxml | `final_policy/training/slow_shove_01_retrained_current_robot/` |
| hh400 | `final_policy/training/slow_shove_02_final/` |
| **Gallop, 3-6.5 m/s** | |
| bound_sym | `gallop_chain/stages/01_bound_from_scratch/` |
| gallop_ft | `gallop_chain/stages/02_bound_to_gallop/` |
| gallop_yaw | `gallop_chain/stages/03_yaw_tracking/` |
| it10_sfw | `gallop_chain/stages/04_wheels_freed_heading_features/` |
| it11_b | `gallop_chain/stages/05_hard_conditions_motor_limits/` |
| it16_c | `gallop_chain/stages/06_sprint_tilt_calf_limits/` |
| stiffknee | `gallop_chain/stages/07_stiff_knee/` |
| it17_a | `gallop_chain/stages/08_speed_cap_7_sideways_tracking/` |
| speed | `gallop_chain/stages/09_calf_limits_and_anchor_removed/` |
| dt25 | `gallop_chain/stages/10_physics_2p5ms/` |
| dt25b | `gallop_chain/stages/11_physics_2p5ms_continued/` |
| cap85 | `gallop_chain/stages/12_commands_up_to_8p5/` |
| push16 | `gallop_chain/stages/13_pushes_1p6_exported_gallop/` |
| GE_a | `gallop_chain/stages/14_euler_yaw_rate_heading/` |
| SP_b | `gallop_chain/stages/15_speed_terms/` |
| SM_a | `gallop_chain/stages/16_mahony_tilt/` |
| ST_a | `gallop_chain/stages/17_tracking_knee_floor_exported_gallop/` |
| V7_g | `gallop_chain/stages/18_low_action_std_exported_gallop/` |
| sg2_sfw … sg2_skp16 (sg2 = sideways gallop) | `gallop_chain/stages/04_…` to `13_…` (each `STAGE.md` names its run) |
| AT_sprint_skp16_s1, AT_sprint2_skp16_s2 | `multi_net_policy_training/gallop_sprint/01_…`, `02_…` |
| RB_gal | `multi_net_policy_training/gallop_robust/` |
| **Trot and gallop chain** | |
| RA_ft, RS_ft, RT_ft, L1pay_ft, L5surf_ft | `trot_gallop_chain/stages/04_…` to `08_…` |
| RLa_ft, trot_19 | `trot_gallop_chain/stages/09a_trot_roll_lock_step_reward/` |
| GT_ft | `trot_gallop_chain/stages/09b_gait_schedule_sprint_teacher/` |
| H4_ft | `trot_gallop_chain/stages/10_gallop_handover_bank_starts/` |
| H4h_ft, h4h | `trot_gallop_chain/stages/11_gallop_hip_band/` |
| r1_TC_ft, TC_150 | `trot_gallop_chain/stages/12_gallop_forward_tracking_low_teacher/` |
| r2_WV_ft, WV_100 | `trot_gallop_chain/stages/13_gallop_tracking_low_band_5p5/` |
| huWr1_ft, Wr1_99, trotgallop_Wr1_99 | `trot_gallop_chain/stages/14_trot_gallop_handup_bank_round1/` |
| **Wheel-speed limit** | |
| wc34mr3_*, wc34r3_* | `wheel_limit_chain/stages/<network>/1_round3_wheel_clip34/` |
| wc34mr40_*, wc34r40_* | `wheel_limit_chain/stages/<network>/2_round4_wheel_clip33/` |
| wc34mr41_*, wc34r41_*, r41 | `wheel_limit_chain/stages/<network>/3_round4p1_self_collision_x1p5/` |
| r51_*, r51 | `wheel_limit_chain/stages/<network>/4_round5p1_handover/` (method in `wheel_limit_chain/code/round5p1_handover/`) |
| **Network files** | |
| gallop.pt | `final_policy/nets/gallop_3_to_6p5_ms.pt` |
| gallop_lo.pt | `final_policy/nets/gallop_recovery_4p75_to_5p5_ms.pt` |
| slow_calm.pt | `final_policy/nets/slow_rolling_below_3_ms.pt` |
| slow_shove.pt | `final_policy/nets/slow_shove_recovery_below_3_ms.pt` |
| stride_robust.pt, stride_robust_above_7_ms.pt | `final_policy/nets/stride_robust_6_to_6p25_ms.pt` (its training folders keep `stride_robust_above_7_ms`) |
| stride_sprint.pt, stride_sprint_above_7p5_ms.pt | `final_policy/nets/stride_sprint_above_6p25_ms.pt` (its training folders keep `stride_sprint_above_7p5_ms`) |
| **Other** | |
| outer_policy_training, outer_router | `multi_net_policy_training/` |
| stride_v3_training | `multi_net_policy_training/stride_v3/` |
| legs_only (repo root) | `gallop_chain/legs_only_trainer/` |
| policy/ | `final_policy/` |

Code folders keep their experiment names (`iterations/it10_heading/`, `it16_sprint/`, …). Saved `params/env.yaml`
files name this code `iterations.<folder>.<module>`, which loads from `iterations/` directly. The stage folders inside `multi_net_policy_training/stride_v3/lineage/` are numbered in training
order; their saved run records keep the original run names.

## Files that seem to be missing

Byte-identical copies are stored once and listed in `COPIES.tsv` (each copy, its sha256 and the file it equals).
Near-copies (per-trainer code that differs in a few lines) are stored as a patch next to the file's
place (`<file>.patch`) and listed in `NEAR_COPIES.tsv` (sha256, shared file, patch, mode). Some folders therefore hold
only an empty `__init__.py`, and a few documents name a file that is not on disk:

- `bash scripts/restore_copies.sh` puts every copy and near-copy back (near-copies need GNU `patch`) and checks each
  against its sha256; with a folder (for example `multi_net_policy_training/stride_v3/`) it restores only that folder;
  `--clean` takes them out again;
- `multi_net_policy_training/slow_net/rebuild_tree.sh`, `wheel_limit_chain/tools/build_tree.py` and
  `wheel_limit_chain/tools/restore_params.py` read the manifests themselves.

Every stage's settings are stored as real `params/agent.yaml`, `env.yaml` and `deploy.yaml` files.
