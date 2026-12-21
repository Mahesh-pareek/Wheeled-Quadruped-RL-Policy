# multi_net_policy_training: the multi-network policy's training code and checkpoints

The training history of the networks that `submission/final.pt` takes from the multi-network line: Stride v3 (grip and
pose networks), the robust and sprint gallop nets, the slow nets and the tilt estimator. In `final.pt` the networks and
the switching between them live in `final_policy/` (`final_policy/README.md`). Several of these nets were then fine-tuned under the
wheel-speed limit in `wheel_limit_chain/`, whose README lists each parent checkpoint.

```mermaid
flowchart LR
  subgraph SL["slow_net_sideways/ (re-run of slow_net/)"]
    direction TB
    L01["01_legs_only_mixed_terrain_joint_limits"] --> L02["02 … 09"] --> L10["10_rolling_up_to_4_exported_slow_calm"]
    L10 --> L12["12_low_action_std_exported_slow_calm"]
    L10 --> L11["11_force_shoves_exported_slow_shove"] --> L13["13_low_action_std_exported_slow_shove"]
  end
  subgraph GR["gallop lines"]
    direction TB
    G13["gallop_chain stage 13"] --> ROB["gallop_robust/<br/>01_robust_from_sideways_gallop_exported_stride_robust"]
    G13 --> SP1["gallop_sprint/<br/>01_sprint_from_sideways_gallop"] --> SP2["02_sprint_longer_calf_free_exported_stride_sprint"]
  end
  subgraph ST["stride_v3/"]
    direction TB
    S01["lineage/01_warm_start_it21_gain12"] --> S02["02 … 06"] --> S07["07_terrain_training_ckpt100<br/>(robust actor, not in final.pt)"]
    GC["lineage/grip_classifiers/"]
    REL["stride_v3_release<br/>(recovery actor, released as is)"]
  end
  subgraph TE["tilt_estimator/"]
    direction TB
    T1["round1_e0"] --> T2["round2_e1"] --> T3["round3_e2 (shipped)"]
  end
  WL["wheel_limit_chain/"]
  L12 --> WL
  L13 --> WL
  ROB --> WL
  SP2 --> WL
  WL --> N1["slow_rolling_below_3_ms.pt<br/>slow_shove_recovery_below_3_ms.pt<br/>stride_robust_6_to_6p25_ms.pt<br/>stride_sprint_above_6p25_ms.pt"]
  GC --> N2["stride_grip_0/1/2.pt"]
  REL --> N3["stride_recovery.pt"]
  T3 --> N4["tilt_est.pt"]

  classDef ppo fill:#dbe8f7,stroke:#1f3b5c,color:#000000
  classDef sup fill:#fbe0d0,stroke:#7a3b12,color:#000000
  classDef rule fill:#ffffff,stroke:#000000,color:#000000
  classDef unused fill:#eeeeee,stroke:#999999,stroke-dasharray:3 3,color:#666666
  classDef io fill:#ffffff,stroke:#999999,stroke-dasharray:3 3,color:#000000
  class L01,L02,L10,L11,L12,L13,ROB,SP1,SP2,S01,S02,REL ppo
  class S07 unused
  class GC,T1,T2,T3 sup
  class G13,WL,N1,N2,N3,N4 io
```

Blue: networks trained with reinforcement learning; orange: supervised networks (grip classifiers, tilt estimator); grey:
not in `final.pt`; dashed boxes: other folders and the `final_policy/nets/` files each line feeds.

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
