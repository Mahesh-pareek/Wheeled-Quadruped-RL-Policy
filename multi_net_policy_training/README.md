# multi_net_policy_training: the multi-network policy's training code and checkpoints

The training history of the networks that `submission/final.pt` takes from the multi-network line: Stride v3 (grip and
pose networks), the robust and sprint gallop nets, the slow nets and the tilt estimator. In `final.pt` the networks and
the switching between them live in `final_policy/` (`final_policy/README.md`). Several of these nets were then fine-tuned under the
wheel-speed limit in `wheel_limit_chain/`, whose README lists each parent checkpoint.

| folder | what it holds | feeds |
|---|---|---|
| `slow_net/` | the original slow-net lineage, five stages: code, recipes and the exact training trees of stages 03-05 ([`README`](slow_net/README.md)); its checkpoints are not stored | `slow_net_sideways/` re-ran it |
| `slow_net_sideways/` | the slow-net lineage re-run with sideways tracking; stage 12 and 13 checkpoints | parents of `slow_rolling_below_3_ms.pt` and `slow_shove_recovery_below_3_ms.pt` (via `wheel_limit_chain/`) |
| `gallop_robust/` | the robust gallop net, checkpoint 599 | parent of the Stride robust net (via `wheel_limit_chain/`) |
| `gallop_sprint/` | the sprint net, two stages | parent of the Stride sprint net (via `wheel_limit_chain/`) |
| `stride_v3/` | Stride v3's training code (an overlay on the starter code), its lineage and release | Stride's grip, pose and recovery networks |
| `tilt_estimator/` | the tilt estimator: data collection, training, export | `tilt_est.pt` |
| `testing_arena/` | the arena: levels L0a-L4mid, their scenes and the scorer | testing only |
| `iterations/`, `scripts/`, `xterra_loco/` | the root code the training trees here were built from | |

**Treat this folder as the repo root** for the commands in its documents and run them from inside
`multi_net_policy_training/`. It is a folder of its own because this line and the gallop chain changed 31 of the same files
(`iterations/hard_conditions.py`, `scripts/chain/chain_stage.sh`, scene XMLs and others) in different ways.

## Copies
Files byte-identical to another file of the repo are stored once: this folder's rows in the repo root's `COPIES.tsv` (and
small near-copies in `NEAR_COPIES.tsv`) give each one's sha256 and the file it equals. `slow_net/rebuild_tree.sh` reads
those lists itself; for anything else that expects the full layout, run `bash scripts/restore_copies.sh
multi_net_policy_training/` from the repo root (`--clean` takes them out again).

## Rebuilding a slow-net training tree
```bash
cd multi_net_policy_training
bash slow_net/rebuild_tree.sh 05_pushes_1p6_exported_slow_calm /tmp/tree_05
```
Stages `03_wheels_heading_sprint_chain`, `04_spike_thigh_clearance` and `05_pushes_1p6_exported_slow_calm` have 149, 150
and 151 files, all checked against `TREE.sha256`.

## Running Stride v3's benchmarks
Stride v3's suites (`iterations/stride_control/benchmarks/v3/surface_suite.json`, `terrain_suite.json`) use 7 generated
scenes that are in `xterra_loco/mjlab/assets/dhav1w/xmls/` at the repo root (run `bash scripts/restore_copies.sh` first;
two are stored as copies). Copy them into the overlay checkout's same folder. The overlay holds only one back-tester file,
`stride_v3/backtester/terrain_catalog.py`: the surface catalog the scenes were generated with (rolling resistance 0.002;
the back-tester's current catalog raised it). Copy the back-tester in, then that file over it:
`cp -rn testers/backtester/backtester/. ../stride/backtester/ && cp multi_net_policy_training/stride_v3/backtester/terrain_catalog.py ../stride/backtester/`.
The generators (`scripts/stride_control/surface_suite.py --seed 42701`, `_scene_builder.resolve_scene`) are deterministic.

`scripts/sim2sim_mujoco_dhav1w.py` here imports `backtester.noise_model`: run it with `PYTHONPATH=../testers/backtester`.

## The slow net retrained on the current robot model
`final_policy/training/slow_shove_01_retrained_current_robot/` is the `slow_net/` lineage trained again with the same code and
the same checkpoint picks (stage 01 `model_3999`, 02 `model_2999`, 03 `model_1600`, 04 `model_600`, 05 `model_600`). The
one change: the two legs-only stages trained on the current `dhav1w.xml` (wheel inertia 0.0007 / 0.0012 kg m²) instead of
the earlier one (0.0012 / 0.0022). `final_policy/training/slow_shove_02_final/` trains it 400 iterations more. Neither is in the
current `final.pt`; they are kept because the tilt estimator's data policies used the second one.
