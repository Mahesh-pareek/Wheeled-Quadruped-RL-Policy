# Navigating across the repository

Where everything is, what it is for, and which folder to open for a given question. Paths are from the repo root.

## Start here

| I want to… | Open |
|---|---|
| use the policy | `submission/final.pt` (TorchScript) with `submission/deploy.yaml`; what it is and cannot do: `submission/MODEL_CARD.md` |
| see how the policy is put together | `policy/README.md` (the tree of networks and switches), `policy/tree.py` (every number in `SETTINGS`) |
| rebuild `final.pt` and check it | `python -I policy/build.py /tmp/out --check submission/final.pt` (prints the largest action difference, 0) |
| know where a network was trained | the table in `policy/README.md`, then the training folder it names (below) |
| retrain a stage | its folder's `README.md` or `STAGE.md`: parent checkpoint, exact settings, code patch, command |
| look up an experiment name (`it10_heading`, `it17_a`, `v6w5`, …) | [Names](#names) below |
| find a file that seems missing | `COPIES.tsv` (byte-identical copies are stored once; `bash scripts/restore_copies.sh [folder]` puts them back) |

## What `final.pt` is made of

```
final.pt
└─ Clamp: leg targets held inside the measured actuator curve ............ policy/blocks.py
   └─ SpeedBands: the gallop drives 1.5-6.5 m/s, the outer policy elsewhere
      ├─ gallop ............................................................ policy/nets/gallop.pt
      │     trained in gallop_chain/ (14 stages)
      └─ outer policy: slow net below 2.0 m/s, Stride v3 above 2.5 m/s, and for reverse and pose
         ├─ slow net, calm ................................................. policy/nets/slow_calm.pt
         │     trained in outer_policy_training/slow_net/ (5 stages)
         ├─ slow net, shove (drives only while the gyro reports a shove) .. policy/nets/slow_shove.pt
         │     trained in policy/training/shove_net/
         └─ Stride v3 (11 networks) ........................................ policy/nets/stride_*.pt
               trained with outer_policy_training/stride_v3/
```
The switching rules hold no trained weights; they are all in `policy/blocks.py`.

## Top-level folders

| path | what it is |
|---|---|
| `submission/` | what is evaluated: `final.pt`, `final_weights.pt` (the gallop's raw checkpoint), `deploy.yaml`, `agent.yaml`, `MODEL_CARD.md` |
| `policy/` | the policy's source: `nets/` (each network once), `blocks.py` (switching), `tree.py` (layout and settings), `build.py` (rebuild and check), `clamp_consts.py` / `.json` (the measured actuator curve), `split_stride.py` (Stride v3 into its 11 networks and back), `training/` (the two networks trained for this policy) |
| `gallop_chain/` | how the gallop was trained: `stages/01_…` to `14_…`, one folder per stage with its checkpoint, `params/`, `STAGE.md` and, where the code differed, `code.patch` |
| `outer_policy_training/` | how the outer policy (slow net + Stride v3) was trained and chosen; treat it as its own repo root for the commands in its documents (see below) |
| `iterations/` | training code of the gallop chain, one folder per experiment ([`iterations/README.md`](iterations/README.md)) |
| `legs_only/` | the legs-only trainer of gallop stages 01-03 (wheels held still) |
| `scripts/` | starter scripts (training, evaluation, `sim2sim_mujoco_dhav1w.py`, `export_final.py`), `chain/chain_stage.sh` (the driver of every chain stage), `restore_copies.sh` |
| `xterra_loco/` | the starter code: robot model (`mjlab/assets/dhav1w/`), runner, task configs, rewards, terrains |
| `COPIES.tsv` | files stored once: each removed copy, its sha256 and the file it equals |
| `README.md`, `xTerra Robotics.pdf`, `docs/`, `TEST.md`, `licenses/` | the organisers' starter material: problem statement, reading list, contract |

## Inside `outer_policy_training/`

Its own copy of the code the outer policy trained with, because it and the gallop chain changed the same files in different ways. Run its documented commands from inside it (`cd outer_policy_training`).

| path | what it is |
|---|---|
| `slow_net/` | the slow net's five stages in training order ([`slow_net/README.md`](outer_policy_training/slow_net/README.md)); `rebuild_tree.sh <stage>` rebuilds a stage's exact code and checks it against its `TREE.sha256` |
| `router_build/` | how the slow net and Stride v3 were first joined into one file (`build/`, `inputs/`); `policy/blocks.py` now does the same with identical actions |
| `stride_v3/` | Stride v3's training code as an overlay on the starter code, with `lineage/` (per-stage configs and source snapshots) and `submission/` (its model card) |
| `arena/` | the arena levels and scorer used to choose between candidates |
| `backtester/` | the evaluation package the arena runs |
| `submission/` | the outer policy's own model card, glossary of terms, and yamls |
| `iterations/`, `scripts/`, `xterra_loco/` | the code versions its training used ([`iterations/README.md`](outer_policy_training/iterations/README.md)) |

## Lineages

**Gallop** (`gallop_chain/stages/`), each stage warm-started from the one before:
```
01_bound_from_scratch → 02_gallop_gap → 03_yaw_terms → 04_wheels_freed_heading_features
→ 05_hard_conditions_motor_limits → 06_sprint_tilt_calf_limits → 07_stiff_knee → 08_speed_cap_7_lateral_term
→ 09_calf_limits_and_anchor_removed → 10_physics_2p5ms → 11_physics_2p5ms_continued → 12_commands_up_to_8p5
→ 13_pushes_1p6 → 14_pushes_1p6_to_2p0  (= submission/final_weights.pt, exported as policy/nets/gallop.pt)
```

**Slow net** (`outer_policy_training/slow_net/`):
```
01_legs_only_mixed_terrain_joint_limits → 02_legs_only_yaw_fix → 03_wheels_chain_end
→ 04_spike_thigh_clearance → 05_stronger_pushes  (exported as policy/nets/slow_calm.pt)
```

**Shove net** (`policy/training/`): the slow-net lineage retrained on the current robot model
(`shove_net_parent_new_robot_xml/`), then `shove_net/` (exported as `policy/nets/slow_shove.pt`).

**Stride v3** (`outer_policy_training/stride_v3/`): starts from the earlier it11_b and it21 checkpoints, then its own
control, sprint, terrain, robust and recovery stages (`lineage/stride_control_v2/`, `lineage/stride_control_v3/`).

## Names

Folders are named for what they hold. Older documents, logs and saved configs use the run names; this maps them.

| run name | folder |
|---|---|
| v5lim | `outer_policy_training/slow_net/01_legs_only_mixed_terrain_joint_limits/` |
| v6w5 | `outer_policy_training/slow_net/02_legs_only_yaw_fix/` |
| it21b | `outer_policy_training/slow_net/03_wheels_chain_end/` |
| spike600 | `outer_policy_training/slow_net/04_spike_thigh_clearance/` |
| spikepush600 | `outer_policy_training/slow_net/05_stronger_pushes/` |
| spikepush600_newxml | `policy/training/shove_net_parent_new_robot_xml/` |
| hh400 | `policy/training/shove_net/` |
| bound_sym, gallop_ft, gallop_yaw | `gallop_chain/stages/01_…`, `02_…`, `03_…` |
| it10_sfw, it11_b, it16_c, stiffknee, it17_a | `gallop_chain/stages/04_…` to `08_…` |
| speed, dt25, dt25b, cap85, push16, push16to20 | `gallop_chain/stages/09_…` to `14_…` |
| F2 router | the outer policy: slow net + Stride v3 (`outer_policy_training/`) |
| outer_router, router_v2, stride_v3_training | old names of `outer_policy_training/`, `router_build/`, `stride_v3/` |

Code folders keep their experiment names (`iterations/it10_heading/`, `it16_sprint/`, …) because every saved
`params/env.yaml` imports them by path; [`iterations/README.md`](iterations/README.md) says what each one is.
The stage names inside `stride_v3/lineage/` are also kept, because they match the stage checkpoints on the Stride
branch.

## Files that seem to be missing

Byte-identical copies are stored once and listed in `COPIES.tsv`. Some folders therefore hold only an empty
`__init__.py`, and a few documents name a file that is not on disk:

- `bash scripts/restore_copies.sh` puts every copy back and checks each against its sha256; with a folder (for example
  `outer_policy_training/stride_v3/`) it restores only that folder; `--clean` takes them out again;
- `outer_policy_training/slow_net/rebuild_tree.sh` reads `COPIES.tsv` itself and needs no restore.
