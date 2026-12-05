# Navigating across the repository

Where everything is, what it is for, and which folder to open for a given question. Paths are from the repo root.

## Start here

| I want to… | Open |
|---|---|
| use the policy | `submission/final.pt` (TorchScript) with `submission/deploy.yaml`; what it is and cannot do: `submission/MODEL_CARD.md` |
| see how the policy is put together | `final_policy/README.md` (the tree of networks and switches), `final_policy/tree.py` (every number in `SETTINGS`) |
| rebuild `final.pt` and check it | `python -I final_policy/build.py /tmp/out --check submission/final.pt` (prints the largest action difference, 0) |
| see how the wheels were limited to 35 rad/s (version 7) | [`TRANSITIONING.md`](TRANSITIONING.md) (what was tried and why), then [`wheel_limit_chain/README.md`](wheel_limit_chain/README.md) (rounds, checkpoints, training code) |
| know where a network was trained | the table in `final_policy/README.md`, then the training folder it names (below) |
| retrain a stage | its folder's `README.md` or `STAGE.md`: parent checkpoint, exact settings, code patch, command |
| look up an experiment name (`it10_heading`, `it17_a`, `v6w5`, …) | [Names](#names) below |
| find a file that seems missing | `COPIES.tsv` (byte-identical copies are stored once) and `NEAR_COPIES.tsv` (near-copies stored as a patch against the shared file); `bash scripts/restore_copies.sh [folder]` puts both back |

## What `final.pt` is made of

```
final.pt
└─ Clamp: torque backstop on the measured actuator curve, inner policy isolated ....... final_policy/blocks.py
   └─ RiseRamp: a rising command climbs at 2.5 m/s^2 to 3 m/s, holds 0.5 s ............ final_policy/blocks.py
      └─ TiltFix: tilt estimate in place of the filter's from 7 m/s .................. final_policy/blocks.py
         │     estimator ...................................................... final_policy/nets/tilt_est.pt
         │     trained in multi_net_policy_training/tilt_estimator/
         └─ GyroCal: gyro bias learned while standing, removed from every frame; filter tilt corrected
            └─ Unstick (hole escape, charges with the shove net) ......................... final_policy/blocks.py
               └─ HeadHold: heading + sideways hold on the turn command, 0.5-7.25 m/s ...... final_policy/blocks.py
                  └─ SpeedBands: the gallop drives 3.05-6.5 m/s and turns in place, the outer policy elsewhere
                     ├─ gallop ................................................... final_policy/nets/gallop_3_to_6p5_ms.pt
                     │     trained in gallop_chain/stages/ (01-17)
                     └─ outer policy: slow net below 3.05 m/s, Stride v3 above 3.5 m/s, and for reverse and pose
                        ├─ slow net, calm ........................................ final_policy/nets/slow_rolling_below_3_ms.pt
                        │     trained in multi_net_policy_training/slow_net_sideways/ (stages 01-10)
                        ├─ slow net, shove (drives only while the gyro reports a shove) final_policy/nets/slow_shove_recovery_below_3_ms.pt
                        │     trained in multi_net_policy_training/slow_net_sideways/ (stage 11)
                        └─ Stride v3 (7 networks) ................................ final_policy/nets/stride_*.pt
                              trained with multi_net_policy_training/stride_v3/; the sprint net in multi_net_policy_training/gallop_sprint/,
                              the robust net in multi_net_policy_training/gallop_robust/
```
The switching rules hold no trained weights; they are all in `final_policy/blocks.py`. A network whose output is unused in a
step only updates its heading filter; `final_policy/eqcheck.py` checks that a rebuilt tree gives the same actions.

From version 7 the Clamp also clips the four wheel velocity targets to +-33 rad/s, the gallop, slow and Stride robust /
sprint networks are the wheel-limit fine-tunes from `wheel_limit_chain/` (see [Lineages](#lineages)), and the network
files carry names that say what they drive (old names in [Names](#names)).

## Top-level folders

| path | what it is |
|---|---|
| `submission/` | what is evaluated: `final.pt`, `final_weights.pt` (the gallop's raw checkpoint), `deploy.yaml`, `agent.yaml`, `MODEL_CARD.md` |
| `final_policy/` | the policy's source: `nets/` (each network once), `blocks.py` (switching), `tree.py` (layout and settings), `build.py` (rebuild and check), `clamp_consts.py` / `.json` (the measured actuator curve), `euler_gallop.py` (the gallop export's heading step), `eqcheck.py` (same-actions check and latency), `training/` (the previous shove net, hh400, no longer in `final.pt`; kept because the tilt estimator's data was collected with speed bands v4, which used it) |
| `gallop_chain/` | how the gallop was trained: `stages/01_…` to `17_…` (04-17 with sideways tracking, whose code is in `sideways_retrain/`), one folder per stage with its checkpoint, `params/`, `STAGE.md` and, where the code differed, `code.patch`; `legs_only_trainer/` (the legs-only trainer of stages 01-03, wheels held still) |
| `multi_net_policy_training/` | how the outer policy (slow net + Stride v3) was trained and chosen; treat it as its own repo root for the commands in its documents (see below) |
| `initial_iterations/` | the first training experiments, one folder per iteration; later stages still train with their code ([`initial_iterations/README.md`](initial_iterations/README.md)) |
| `testers/backtester/` | the back-tester with the robot's real sensing and motors (Mahony filter, delays, hardware noise, measured leg curve), the 21-case safety suite and the 13-case yaw and lateral suite, a run script and the results per policy ([`README.md`](testers/backtester/README.md)) |
| `scripts/` | starter scripts (training, evaluation, `sim2sim_mujoco_dhav1w.py`, `export_final.py`), `chain/chain_stage.sh` (the driver of every chain stage), `restore_copies.sh` |
| `xterra_loco/` | the starter code: robot model (`mjlab/assets/dhav1w/`), runner, task configs, rewards, terrains |
| `wheel_limit_chain/` | version 7: the networks fine-tuned so on-ground wheel speed stays at or below 35 rad/s; `stages/<network>/` (configs once, `history.yaml`, one folder per round with its checkpoint and training log), `code/` (only the files each training tree changed, with a manifest; `tools/build_tree.py` rebuilds the trees) ([`README.md`](wheel_limit_chain/README.md)) |
| `drivelab_simulator/` | DriveLab: an interactive MuJoCo test bench for any `final.pt` (browser UI, 18 test worlds, payloads, event and joint-limit recorder, short evaluation protocol in `evaluation/`); a tool only, no policy or training code ([`README.md`](drivelab_simulator/README.md)) |
| `TRANSITIONING.md` | the move from 45 rad/s to 33-35 rad/s wheel speed: the constraint, why it is hard, every attempt in order and its result |
| `COPIES.tsv` | files stored once: each removed copy, its sha256 and the file it equals |
| `NEAR_COPIES.tsv`, `<file>.patch` | a stage's or trainer's version of a shared file, stored as a patch in the file's own folder (`agent.yaml` → `agent.yaml.patch`): the manifest has each file's sha256, the shared file, the patch and the file mode |
| `README.md`, `xTerra Robotics.pdf`, `docs/wheel_legged_rl_research.md`, `TEST.md`, `licenses/` | the organisers' starter material: problem statement, reading list, contract |
| `docs/testing/` | the testing documents: back-tester scope, metrics, the scorecard and the simulator's assumptions |

## Inside `multi_net_policy_training/`

Its own copy of the code the outer policy trained with, because it and the gallop chain changed the same files in different ways. Run its documented commands from inside it (`cd multi_net_policy_training`).

| path | what it is |
|---|---|
| `slow_net/` | code and recipes of the original slow-net lineage, five stages (speed bands v2's slow net; checkpoints not stored) ([`slow_net/README.md`](multi_net_policy_training/slow_net/README.md)); `rebuild_tree.sh <stage>` rebuilds a stage's exact code and checks it against its `TREE.sha256` |
| `slow_net_sideways/` | the slow net in `final.pt`: `slow_net/`'s lineage re-run with sideways tracking, then taught to roll up to 3 and then 4 m/s with less hip tuck and trained under force shoves, eleven stages (10: calm net, 11: shove net) ([`README.md`](multi_net_policy_training/slow_net_sideways/README.md)) |
| `gallop_sprint/` | the sprint net in `final.pt`: Stride v3's sprint recipe from the sideways gallop, two stages and `code.patch` ([`README.md`](multi_net_policy_training/gallop_sprint/README.md)) |
| `gallop_robust/` | the robust net in `final.pt`: Stride v3's robust recipe from the sideways gallop, one stage and `code.patch` ([`README.md`](multi_net_policy_training/gallop_robust/README.md)) |
| `tilt_estimator/` | the tilt estimator in `final.pt`: data suites, data policies, training and the shipped checkpoint ([`README.md`](multi_net_policy_training/tilt_estimator/README.md)) |
| `stride_v3/` | Stride v3's training and export code as an overlay on the starter code, with `lineage/` (the stages behind the robust actor and the grip classifiers) and `submission/` (its model card, pose and robust settings) |
| `arena/` | the arena levels and scorer used to choose between candidates |
| `backtester/` | the evaluation package the arena runs |
| `submission/` | the outer policy's own model card, glossary of terms, and yamls |
| `iterations/`, `scripts/`, `xterra_loco/` | the code versions its training used ([`iterations/README.md`](multi_net_policy_training/iterations/README.md)) |

## Lineages

**Gallop** (`gallop_chain/stages/`), each stage warm-started from the one before:
```
01_bound_from_scratch → 02_bound_to_gallop → 03_yaw_tracking → 04_wheels_freed_heading_features
→ 05_hard_conditions_motor_limits → 06_sprint_tilt_calf_limits → 07_stiff_knee → 08_speed_cap_7_sideways_tracking
→ 09_calf_limits_and_anchor_removed → 10_physics_2p5ms → 11_physics_2p5ms_continued → 12_commands_up_to_8p5
→ 13_pushes_1p6_exported_gallop (speed bands v3-v4's gallop) → 14_euler_yaw_rate_heading → 15_speed_terms
→ 16_mahony_tilt → 17_tracking_knee_floor_exported_gallop → 18_low_action_std_exported_gallop
  (= submission/final_weights.pt, exported as final_policy/nets/gallop_3_to_6p5_ms.pt)
```

Stages 04-18 ran with sideways tracking (`gallop_chain/sideways_retrain/`).

**Slow net, original lineage** (`multi_net_policy_training/slow_net/`, code and recipes; `slow_net_sideways/` re-ran it for `final.pt`):
```
01_legs_only_mixed_terrain_joint_limits → 02_legs_only_no_veering → 03_wheels_heading_sprint_chain
→ 04_spike_thigh_clearance → 05_pushes_1p6_exported_slow_calm
```

**Slow net in `final.pt`** (`multi_net_policy_training/slow_net_sideways/`):
```
01_legs_only_mixed_terrain_joint_limits → 02_legs_only_no_veering → 03_wheels_freed_heading_hard_conditions
→ 04_sprint_tilt_calf_limits_stock_rewards → 05_fast_cap_and_cheetah_stages → 06_spike_thigh_clearance
→ 07_pushes_1p6_exported_slow_calm (speed bands v3's slow net) → 08_wheel_rolling_up_to_3
→ 09_hip_tuck_exported_slow_calm (speed bands v4's slow net) → 10_rolling_up_to_4_exported_slow_calm
   ├→ 11_force_shoves_exported_slow_shove → 13_low_action_std_exported_slow_shove (final_policy/nets/slow_shove_recovery_below_3_ms.pt)
   └→ 12_low_action_std_exported_slow_calm (final_policy/nets/slow_rolling_below_3_ms.pt)
```

**Sprint net in `final.pt`** (`multi_net_policy_training/gallop_sprint/`): gallop stage 13 → `01_sprint_from_sideways_gallop`
→ `02_sprint_longer_calf_free_exported_stride_sprint` (exported as final_policy/nets/stride_sprint_above_6p25_ms.pt from version 9).

**Robust net in `final.pt`** (`multi_net_policy_training/gallop_robust/`): a gain-12 export of gallop stage 13 →
the robust stage, `model_599.pt` (exported as final_policy/nets/stride_robust_6_to_6p25_ms.pt from version 9).

**Previous shove net** (`final_policy/training/`, speed bands v4's, no longer in `final.pt`): the slow-net lineage retrained
on the current robot model (`slow_shove_01_retrained_current_robot/`), then `slow_shove_02_final/`. The shove net in
`final.pt` is `slow_net_sideways/13_low_action_std_exported_slow_shove/` (stage 11 trained on with low action noise).

**Stride v3** (`multi_net_policy_training/stride_v3/`): the Stride networks `final.pt` still uses. Speed bands v3's robust
actor started from the earlier it21 checkpoint, then prior control and terrain stages (`lineage/`); the grip
classifiers are in the same folder; pose is an export of it11 model 600. The sprint net is in `gallop_sprint/`, the
robust net now in `gallop_robust/`.

**Wheel-speed limit, version 7** (`wheel_limit_chain/stages/<network>/`; [`TRANSITIONING.md`](TRANSITIONING.md) has the background):
```
version 6 / 5 parents -> 1_round3_wheel_clip34 (all six networks, clip 34)
-> 2_round4_wheel_clip33 (both gallops and both Stride networks; clip 33)
-> 3_round4p1_self_collision_x1p5 (the same four, self-collision and clearance x1.5; version 7's networks)
the two slow networks stop at round 3.
3_round4p1_self_collision_x1p5 -> 4_round5p1_handover (hand-over training of the same four; version 9)
```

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
| **Previous shove net** | |
| spikepush600_newxml | `final_policy/training/slow_shove_01_retrained_current_robot/` |
| hh400 | `final_policy/training/slow_shove_02_final/` |
| **Gallop** | |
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
| sideways v5lim, v6w5, it11_b, it16_c, it21b, spike600, spikepush600, roll_v1, tuckB_v1 | `multi_net_policy_training/slow_net_sideways/01_…` to `09_…` |
| r4b, r4b_v1 | `multi_net_policy_training/slow_net_sideways/10_rolling_up_to_4_exported_slow_calm/` |
| ssA, ssA_v1 | `multi_net_policy_training/slow_net_sideways/11_force_shoves_exported_slow_shove/` |
| lsC_v1 | `multi_net_policy_training/slow_net_sideways/12_low_action_std_exported_slow_calm/` |
| lsS_v1 | `multi_net_policy_training/slow_net_sideways/13_low_action_std_exported_slow_shove/` |
| AT_sprint_skp16_s1, AT_sprint2_skp16_s2 | `multi_net_policy_training/gallop_sprint/01_…`, `02_…` |
| RB_gal | `multi_net_policy_training/gallop_robust/01_…` |
| **Network files, from version 7** | |
| gallop_lo.pt (until version 6) | `final_policy/nets/gallop_recovery_4p75_to_5p5_ms.pt` |
| slow_shove.pt (until version 6) | `final_policy/nets/slow_shove_recovery_below_3_ms.pt` |
| slow_calm.pt (until version 6) | `final_policy/nets/slow_rolling_below_3_ms.pt` |
| stride_robust.pt (until version 6) | `final_policy/nets/stride_robust_above_7_ms.pt` (versions 7-8), `final_policy/nets/stride_robust_6_to_6p25_ms.pt` (version 9) |
| stride_sprint.pt (until version 6) | `final_policy/nets/stride_sprint_above_7p5_ms.pt` (versions 7-8), `final_policy/nets/stride_sprint_above_6p25_ms.pt` (version 9) |
| gallop.pt (until version 6) | `final_policy/nets/gallop_3_to_6p5_ms.pt` |
| **Wheel-speed limit** | |
| wc34mr3_*, wc34r3_* | `wheel_limit_chain/stages/<network>/1_round3_wheel_clip34/` |
| wc34mr40_*, wc34r40_* | `wheel_limit_chain/stages/<network>/2_round4_wheel_clip33/` |
| wc34mr41_*, wc34r41_*, r41 | `wheel_limit_chain/stages/<network>/3_round4p1_self_collision_x1p5/` (version 7) |
| r51_*, r51 | `wheel_limit_chain/stages/<network>/4_round5p1_handover/` (version 9; method in `wheel_limit_chain/code/round5p1_handover/`) |
| **Other** | |
| F2 router | the outer policy: slow net + Stride v3, trained in `multi_net_policy_training/` |
| outer_router | `multi_net_policy_training/` |
| router_v2 | the F2 router's build folder; not kept (`final_policy/blocks.py` does the switching) |
| stride_v3_training | `multi_net_policy_training/stride_v3/` |
| legs_only (repo root) | `gallop_chain/legs_only_trainer/` |
| 03_wheels_chain_end, 05_stronger_pushes, shove_net, shove_net_parent_new_robot_xml, 02_gallop_gap, 03_yaw_terms, 08_speed_cap_7_lateral_term | names used for one day before the current ones; same folders as above |

Code folders keep their experiment names (`initial_iterations/it10_heading/`, `it16_sprint/`, …). Saved `params/env.yaml`
files name this code by its old name, `iterations.<folder>.<module>`; `iterations.py` at the repo root maps that name to
`initial_iterations/`. [`initial_iterations/README.md`](initial_iterations/README.md) says what each folder is.
The stage folders inside `stride_v3/lineage/` are numbered in training order; their saved run records keep the original run names.

## Files that seem to be missing

Byte-identical copies are stored once and listed in `COPIES.tsv`. Near-copies (per-stage source snapshots, per-trainer
copies of `initial_iterations/` and of the back-tester / simulator scripts, stage `params/` that differ in a few lines) are stored
as a patch against the shared file, kept next to it as `<file>.patch` and listed in `NEAR_COPIES.tsv`; a `params/` folder held wholly that way has a
`SAME_AS.txt` naming its source. Some folders therefore hold only an empty
`__init__.py`, and a few documents name a file that is not on disk:

- `bash scripts/restore_copies.sh` puts every copy and near-copy back (near-copies need GNU `patch`) and checks each against its sha256; with a folder (for example
  `multi_net_policy_training/stride_v3/`) it restores only that folder; `--clean` takes them out again;
- `multi_net_policy_training/slow_net/rebuild_tree.sh` reads `COPIES.tsv` itself and needs no restore.
