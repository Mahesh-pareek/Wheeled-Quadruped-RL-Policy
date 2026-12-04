# Wheel-speed limit chain (rounds 3, 4 and 4.1)

Every network of speed bands v6 that has a stored training checkpoint and drives the robot, fine-tuned so the wheel speed
under load stays at or below 35 rad/s. The motor model keeps its 45 rad/s no-load speed. Network shapes and the policy
tree are unchanged.

```
v6 / v5 parents (already in this repository)
  -> round3_first_wheel_limit_clip34   all six networks
  -> round4_wheel_clip33               gallop_3_to_6p5_ms, gallop_recovery_4p75_to_5p5_ms, stride_robust_above_7_ms, stride_sprint_above_7p5_ms
  -> round4_1_self_collision_x1p5      the same four, self-collision and clearance penalties x1.5
slow_rolling_below_3_ms and slow_shove_recovery_below_3_ms stop at round 3.
version 6 parents -> round4_2_limit_stepped_45_40_35 (Stride stages A-D, F, G; gallop stages A-C so far)
```

## Parents of round 3

| network | parent |
|---|---|
| gallop_3_to_6p5_ms | `submission/final_weights.pt` of version 5 (gallop chain stage 18) |
| gallop_recovery_4p75_to_5p5_ms | `gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/model_600.pt` |
| slow_rolling_below_3_ms | `outer_policy_training/slow_net_sideways/12_low_action_std_exported_slow_calm/model_200.pt` |
| slow_shove_recovery_below_3_ms | `outer_policy_training/slow_net_sideways/13_low_action_std_exported_slow_shove/model_200.pt` |
| stride_robust_above_7_ms | `outer_policy_training/gallop_robust/01_robust_from_sideways_gallop_exported_stride_robust/model_599.pt` |
| stride_sprint_above_7p5_ms | `outer_policy_training/gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint/model_1999.pt` |

Rounds 4 and 4.1 each start from the previous round's checkpoint of the same net.

## The constraint

- Wheel velocity targets are clipped (34 rad/s in round 3, 33 rad/s from round 4).
- Penalties on measured wheel speed from 31 rad/s, steeper above 35 rad/s.
- Gallop family: constraints-as-terminations on wheel speed above 35 rad/s.
- Training surfaces and terrain weighted towards the cases earlier versions failed on.

The exact knobs are in the stage scripts: `code/gallop_training/scripts/chain/wheelcap_stage.sh`,
`code/stride_training/scripts/wheelcap_stage.sh` and `code/slow_training/scripts/chain/wheelcap_slow.sh` (select the round with `WC_ROUND`).

## Folders

- `code/gallop_training`, `code/stride_training`, `code/slow_training`: the training code of the gallop networks,
  the Stride networks and the slow networks. Each folder holds only the files that tree changed or
  added. Its `MANIFEST.tsv` lists every code file of the tree as trained, where the file comes from (this folder, or a file
  of this repository) and its sha256.
- `build_tree.py <tree> <out_dir>`: rebuilds a full training tree from its manifest, checking every file, and copies in
  the repository's robot model. Run the stage scripts from the rebuilt tree, e.g.
  `python wheel_limit_chain/build_tree.py gallop_training /tmp/gallop_training && cd /tmp/gallop_training && WC_ROUND=41 bash scripts/chain/wheelcap_stage.sh gallop 4096 cuda:0 601`.
  Text files are compared with LF line ends, as git stores them.
- `stages/<network>/`: `params/` holds the config of the exported round; `history.yaml` lists every round with its run
  name, iterations, checkpoint, sha256 and the exact line changes of `agent.yaml`, `deploy.yaml` and `env.yaml` against
  `params/`; `<round>/` holds that round's checkpoint and `training_log.csv`. Config files that are byte-identical between
  networks (the gallops' and the slow nets' `deploy.yaml`) are stored once in `stages/common/`.
- `restore_params.py <history.yaml> <round> <out_dir>`: writes a round's three config files, checking each sha256.
- `assemble.py`, `set_wheel_clip.py`: a record of how each net was exported, the wheel clip set and the tree built.
  `assemble.py` rebuilds the gallop and Stride trees with `build_tree.py`; it also needs the export `params/` and a copy of
  the policy tree beside it (`params/`, `repo/`), which are not here.
- Some modules hold further options that are off unless their variable is set.

## Round 4.2 (version 8): `stages/<network>/round4_2_limit_stepped_45_40_35/`

`params/` (the exported stage), `history.yaml` (every stage with its run name, iterations, checkpoint, sha256 and exact
config changes against `params/`), and one folder per stage with its checkpoint and `training_log.csv`.

| stage | Stride networks | gallop networks |
|---|---|---|
| A | `A_limit45_clip43`: limit 45, from the version 6 parent, self-collision and clearance x1.5 | `A_limit45_clip43`: limit 45, from the version 5 / 6 parent |
| B | `B_limit40_clip38` | `B_limit40_clip38_anchor_off`: the hold to the parent's actions is off |
| C | `C_limit35_clip33` | `C_limit35_clip33_all_disturbances`: stairs, ledges, battery sag, low grip, heavy loads, IMU errors, shoves; part-trained |
| D | `D_self_collision_x2_force_shoves` | still training |
| E | (none: E is the gallops' settle stage) | still training |
| F | `F_payload_delay_shoves_kicks`: 3001 iterations, progress x1.6, no anchor, action delay, rigid payload, shoves and side kicks | |
| G | `G_settle`: exported (version 8) | |

- **Wheel limit and clip:** each stage penalises wheel speed above a limit and clips the velocity targets 2 rad/s below it.
- The part-trained gallops are used only by `policy/alternatives/round4_2_gallops_part_trained`. Stage H (a consolidation stage) is not in version 8.
- **How the stages were run:** each network's stages one after another in one GPU job, from its rebuilt tree, 4096
  environments for the gallops and 1024 for the Stride networks:
  `ANNEAL=<A..D> bash scripts/wheelcap_anneal.sh <robust|sprint> 1024 cuda:0 <iterations>` and
  `ANNEAL=<F|G> bash scripts/wheelcap_r42.sh <robust|sprint> 1024 cuda:0 <iterations>` (in `code/stride_training`),
  `ANNEAL=<A|B|C> bash scripts/chain/wheelcap_r42.sh <gallop|gallop_lo> 4096 cuda:0 <iterations>` (in `code/gallop_training`).
  The scripts know the stages by their letters.

## Names

**Network files.** From version 7 the networks carry names that say what they drive:

| until version 6 | from version 7 | drives |
|---|---|---|
| `gallop.pt` | `gallop_3_to_6p5_ms.pt` | the gallop band, 3.05-6.5 m/s (and Stride's nominal slot) |
| `gallop_lo.pt` | `gallop_recovery_4p75_to_5p5_ms.pt` | the gallop band's recovery net, 4.75-5.5 m/s |
| `slow_calm.pt` | `slow_rolling_below_3_ms.pt` | below 3.05 m/s |
| `slow_shove.pt` | `slow_shove_recovery_below_3_ms.pt` | below 3.05 m/s while the gyro reports a shove |
| `stride_robust.pt` | `stride_robust_above_7_ms.pt` | Stride's robust expert, blended in from 7 m/s and at the start of a dash |
| `stride_sprint.pt` | `stride_sprint_above_7p5_ms.pt` | Stride's sprint expert, blended in from 7 to 7.5 m/s |

Documents of earlier versions (`gallop_chain/`, `outer_policy_training/`) keep the old names.

**Inside the training scripts** (recorded as they ran, so unchanged): the script argument `gallop` / `gallop_lo` is
`gallop_3_to_6p5_ms` / `gallop_recovery_4p75_to_5p5_ms`, `calm` / `shove` are the slow networks, `robust` / `sprint` the
Stride networks. `XTWC_*` variables set the wheel-speed limit ("wheel cap").

**Run names** (recorded in `history.yaml` and the training logs, unchanged): `wc34mr3_*` and `wc34r3_*` are round 3
(`round3_first_wheel_limit_clip34`), `wc34mr40_*` and `wc34r40_*` round 4 (`round4_wheel_clip33`), `wc34mr41_*` and
`wc34r41_*` round 4.1 (`round4_1_self_collision_x1p5`). `wc34an_*` (Stride stages A-D) and `wc34r42_*` are round 4.2 (`round4_2_limit_stepped_45_40_35`); `r42s` was this version's build and
`r42c` the alternative (`policy/alternatives/round4_2_gallops_part_trained`). "wc34" is a historical label; the limit is 35 rad/s.

## Checkpoints (sha256)

| file | sha256 |
|---|---|
| `stages/gallop_3_to_6p5_ms/round3_first_wheel_limit_clip34/model_800.pt` | `dadd61ac4d34ca96a1f038f6e762ce7e0b6ec0fecacd63e2dacd70ccaa9f36e0` |
| `stages/gallop_recovery_4p75_to_5p5_ms/round3_first_wheel_limit_clip34/model_600.pt` | `fed6d58d77c53e88619de60fdb89e561a393fcf393fcc84a3a418a533154bf3a` |
| `stages/slow_rolling_below_3_ms/round3_first_wheel_limit_clip34/model_600.pt` | `81a1f9c39965e1ba3e84ba897a854a8e75fd3db32cf8b98363887a33361fdb28` |
| `stages/slow_shove_recovery_below_3_ms/round3_first_wheel_limit_clip34/model_600.pt` | `6f6f74d6292882f22b947c3ecc46212fd56440c08fea355c1c0026c11a306e6a` |
| `stages/stride_robust_above_7_ms/round3_first_wheel_limit_clip34/model_600.pt` | `fc1f34b6010970127da144a17ea06ed8e6b0a5375d8bb8349ceadf9b304d3d1c` |
| `stages/stride_sprint_above_7p5_ms/round3_first_wheel_limit_clip34/model_800.pt` | `1a28285a1a917c6b31101912e3d4f4603aca0684d4741aae13685e173049ed2a` |
| `stages/gallop_3_to_6p5_ms/round4_wheel_clip33/model_600.pt` | `6697ad2dd9256867d367284cde33de0bea79142763f2c94d31ee5d62c85797c4` |
| `stages/gallop_recovery_4p75_to_5p5_ms/round4_wheel_clip33/model_600.pt` | `cfeeb9d2589c0e74177c41a67ab6216279a958144eb0df994ea19083ec53124f` |
| `stages/stride_robust_above_7_ms/round4_wheel_clip33/model_600.pt` | `ba9778d4a2d422b193a93834bc4454f9d90de327f8283c4a5250507a649ca632` |
| `stages/stride_sprint_above_7p5_ms/round4_wheel_clip33/model_800.pt` | `ec62e70b6c7f0ad5a6b72bddca8705f0c77f8c84a75c34525b543a314b65087d` |
| `stages/gallop_3_to_6p5_ms/round4_1_self_collision_x1p5/model_600.pt` | `006baf6f84f17357998dc589c8616a5c38338251c69542015af16d60e5bdc1b7` |
| `stages/gallop_recovery_4p75_to_5p5_ms/round4_1_self_collision_x1p5/model_600.pt` | `a0cf36dcb5868e6f5c270671f5970364b78729fc7a1ed3f6c96bdc0f74caf18c` |
| `stages/stride_robust_above_7_ms/round4_1_self_collision_x1p5/model_600.pt` | `e8d4a83877d328110fb38ef1ce426ea753462085c6f506f0a35ee70f11c7e7d5` |
| `stages/stride_sprint_above_7p5_ms/round4_1_self_collision_x1p5/model_800.pt` | `6bac1bbecbacf18cd41a623bc280b8ff9767cef65aef2ea3265a381c494e8154` |

`submission/final.pt`: `59c136ea9ea1a590d4717792b8fa9caf020e6a281186bad57f86eda01fd38544`
