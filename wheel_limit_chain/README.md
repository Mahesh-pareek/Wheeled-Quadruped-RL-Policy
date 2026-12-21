# Wheel-speed limit chain (rounds 3, 4, 4.1 and 5.1)

Every network of version 6 that has a stored training checkpoint and drives the robot, fine-tuned so the wheel speed
under load stays at or below 35 rad/s. The motor model keeps its 45 rad/s no-load speed. Network shapes and the policy
tree are unchanged.

```mermaid
flowchart LR
  subgraph P["Parents"]
    direction TB
    PG["gallop_chain stage 18"]
    PC["slow_net_sideways stage 12 (calm)"]
    PS["slow_net_sideways stage 13 (shove)"]
    PR["gallop_robust model_599"]
    PP["gallop_sprint stage 02"]
  end
  subgraph R["stages/#lt;network#gt;/"]
    direction TB
    G3["gallop_3_to_6p5_ms<br/>1_round3_wheel_clip34"] --> G4["2_round4_wheel_clip33"] --> G41["3_round4p1_self_collision_x1p5"] --> G51["4_round5p1_handover"]
    C3["slow_rolling_below_3_ms<br/>1_round3_wheel_clip34"]
    S3["slow_shove_recovery_below_3_ms<br/>1_round3_wheel_clip34"]
    R3["stride_robust_above_7_ms<br/>1_round3_wheel_clip34"] --> R4["2_round4_wheel_clip33"] --> R41["3_round4p1_self_collision_x1p5"] --> R51["4_round5p1_handover"]
    P3["stride_sprint_above_7p5_ms<br/>1_round3_wheel_clip34"] --> P4["2_round4_wheel_clip33"] --> P41["3_round4p1_self_collision_x1p5"] --> P51["4_round5p1_handover"]
  end
  subgraph N["final_policy/nets/"]
    direction TB
    NG["gallop_3_to_6p5_ms.pt"]
    NC["slow_rolling_below_3_ms.pt"]
    NS["slow_shove_recovery_below_3_ms.pt"]
    NR["stride_robust_6_to_6p25_ms.pt"]
    NP["stride_sprint_above_6p25_ms.pt"]
  end
  PG --> G3
  PC --> C3
  PS --> S3
  PR --> R3
  PP --> P3
  G51 --> NG
  C3 --> NC
  S3 --> NS
  R51 --> NR
  P51 --> NP

  classDef ppo fill:#dbe8f7,stroke:#1f3b5c,color:#000000
  classDef sup fill:#fbe0d0,stroke:#7a3b12,color:#000000
  classDef rule fill:#ffffff,stroke:#000000,color:#000000
  classDef unused fill:#eeeeee,stroke:#999999,stroke-dasharray:3 3,color:#666666
  classDef io fill:#ffffff,stroke:#999999,stroke-dasharray:3 3,color:#000000
  class G3,G4,G41,G51,C3,S3,R3,R4,R41,R51,P3,P4,P41,P51 ppo
  class PG,PC,PS,PR,PP,NG,NC,NS,NR,NP io
```

The slow nets stop at round 3. `gallop_recovery_4p75_to_5p5_ms` also went through every round, but its wheel-limit
training is not stored because version 10 does not use it.

## Parents of round 3

| network | parent |
|---|---|
| gallop_3_to_6p5_ms | `submission/final_weights.pt` of version 5 (gallop chain stage 18) |
| gallop_recovery_4p75_to_5p5_ms | `gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/model_600.pt` (its wheel-limit training is not stored because version 10 does not use it) |
| slow_rolling_below_3_ms | `multi_net_policy_training/slow_net_sideways/12_low_action_std_exported_slow_calm/model_200.pt` |
| slow_shove_recovery_below_3_ms | `multi_net_policy_training/slow_net_sideways/13_low_action_std_exported_slow_shove/model_200.pt` |
| stride_robust_above_7_ms | `multi_net_policy_training/gallop_robust/model_599.pt` |
| stride_sprint_above_7p5_ms | `multi_net_policy_training/gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint/model_1999.pt` |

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
- `tools/build_tree.py <tree> <out_dir>`: rebuilds a full training tree from its manifest, checking every file, and copies in
  the repository's robot model. Run the stage scripts from the rebuilt tree, e.g.
  `python wheel_limit_chain/tools/build_tree.py gallop_training /tmp/gallop_training && cd /tmp/gallop_training && WC_ROUND=41 bash scripts/chain/wheelcap_stage.sh gallop 4096 cuda:0 601`.
  Text files are compared with LF line ends, as git stores them.
  Five stored files differ from the trained copies only where a pull-request number was replaced by a version name (one
  comment or file name each). The manifests carry the stored files' sha256; the trained copies' sha256 were
  `iterations/wheel_cap.py` `94f2f30e…` (gallop and Stride trees) and `297c9324…` (slow tree), Stride
  `iterations/gallop_ft.py` `96f59523…` and Stride `scripts/wheelcap_stage.sh` `c2ac038d…`. In that script the warm-start
  file is now `warm/v4_robust_model_599.pt`; the code runs unchanged otherwise.
- `stages/<network>/`: `params/` holds the config of the exported round; `history.yaml` lists every round with its run
  name, iterations, checkpoint, sha256 and the exact line changes of `agent.yaml`, `deploy.yaml` and `env.yaml` against
  `params/`; `<round>/` holds that round's checkpoint and `training_log.csv`. Config files that are byte-identical between
  networks (the gallops' and the slow nets' `deploy.yaml`) are stored once in `stages/common/`; the history files point there.
- `tools/restore_params.py <history.yaml> <round> <out_dir>`: writes a round's three config files, checking each sha256.
- `tools/assemble.py`, `tools/set_wheel_clip.py`: a record of how each net was exported, the wheel clip set and the tree
  built. They do not run as is: `assemble.py` also needs the export `params/` and a copy of the policy tree (`repo/`), which
  are not in this repository.
- `code/round5p1_handover/`: round 5.1's hand-over code and run scripts.
- Some modules hold further options that are off unless their variable is set.

## Round 5.1, hand-over training (version 9): `stages/<network>/4_round5p1_handover/`

The four round 4.1 networks trained on hand-overs from their neighbours; code, method and how it was run in
[`code/round5p1_handover/README.md`](code/round5p1_handover/README.md). Each network folder has `params/`, `history.yaml` and the
run's checkpoint and `training_log.csv`; `gallop_recovery_4p75_to_5p5_ms` has no folder (its wheel-limit training is not stored because version 10 does not use it).

## Checkpoints (sha256)

| file | sha256 |
|---|---|
| `stages/gallop_3_to_6p5_ms/1_round3_wheel_clip34/model_800.pt` | `dadd61ac4d34ca96a1f038f6e762ce7e0b6ec0fecacd63e2dacd70ccaa9f36e0` |
| `stages/slow_rolling_below_3_ms/1_round3_wheel_clip34/model_600.pt` | `81a1f9c39965e1ba3e84ba897a854a8e75fd3db32cf8b98363887a33361fdb28` |
| `stages/slow_shove_recovery_below_3_ms/1_round3_wheel_clip34/model_600.pt` | `6f6f74d6292882f22b947c3ecc46212fd56440c08fea355c1c0026c11a306e6a` |
| `stages/stride_robust_above_7_ms/1_round3_wheel_clip34/model_600.pt` | `fc1f34b6010970127da144a17ea06ed8e6b0a5375d8bb8349ceadf9b304d3d1c` |
| `stages/stride_sprint_above_7p5_ms/1_round3_wheel_clip34/model_800.pt` | `1a28285a1a917c6b31101912e3d4f4603aca0684d4741aae13685e173049ed2a` |
| `stages/gallop_3_to_6p5_ms/2_round4_wheel_clip33/model_600.pt` | `6697ad2dd9256867d367284cde33de0bea79142763f2c94d31ee5d62c85797c4` |
| `stages/stride_robust_above_7_ms/2_round4_wheel_clip33/model_600.pt` | `ba9778d4a2d422b193a93834bc4454f9d90de327f8283c4a5250507a649ca632` |
| `stages/stride_sprint_above_7p5_ms/2_round4_wheel_clip33/model_800.pt` | `ec62e70b6c7f0ad5a6b72bddca8705f0c77f8c84a75c34525b543a314b65087d` |
| `stages/gallop_3_to_6p5_ms/3_round4p1_self_collision_x1p5/model_600.pt` | `006baf6f84f17357998dc589c8616a5c38338251c69542015af16d60e5bdc1b7` |
| `stages/stride_robust_above_7_ms/3_round4p1_self_collision_x1p5/model_600.pt` | `e8d4a83877d328110fb38ef1ce426ea753462085c6f506f0a35ee70f11c7e7d5` |
| `stages/stride_sprint_above_7p5_ms/3_round4p1_self_collision_x1p5/model_800.pt` | `6bac1bbecbacf18cd41a623bc280b8ff9767cef65aef2ea3265a381c494e8154` |
| `stages/gallop_3_to_6p5_ms/4_round5p1_handover/full_run/model_600.pt` | `30eb2ff8bad7880eec49940839e6720f9b7309c93e86ee6372b44adc324aa837` |
| `stages/stride_robust_above_7_ms/4_round5p1_handover/full_run/model_600.pt` | `753b9ecac11045325e7fd9249dca8c89419a1af0ca7919ed4a9f5276d977a6a6` |
| `stages/stride_sprint_above_7p5_ms/4_round5p1_handover/full_run/model_800.pt` | `260c954d9b8b168d29b5b336277c131fffe90704224571a423003c7f236b8885` |

Version 6's `submission/final.pt` (the parents' build): `59c136ea9ea1a590d4717792b8fa9caf020e6a281186bad57f86eda01fd38544`

## Which checkpoints the current build uses

| `final_policy/nets/` file | checkpoint here |
|---|---|
| `slow_rolling_below_3_ms.pt` | `stages/slow_rolling_below_3_ms/1_round3_wheel_clip34/model_600.pt` |
| `slow_shove_recovery_below_3_ms.pt` | `stages/slow_shove_recovery_below_3_ms/1_round3_wheel_clip34/model_600.pt` |
| `gallop_3_to_6p5_ms.pt` (only the Stride branch's nominal slot: reverse, pose, below its terrain band) | `stages/gallop_3_to_6p5_ms/4_round5p1_handover/full_run/model_600.pt` |
| `stride_robust_6_to_6p25_ms.pt` | `stages/stride_robust_above_7_ms/4_round5p1_handover/full_run/model_600.pt` |
| `stride_sprint_above_6p25_ms.pt` | `stages/stride_sprint_above_7p5_ms/4_round5p1_handover/full_run/model_800.pt` |
| `gallop_recovery_4p75_to_5p5_ms.pt`: **not used** (its slot holds the trot); kept so the older layout still builds | none: its wheel-limit training is not stored because version 10 does not use it |

The other networks in `final_policy/nets/` (trot, the 6-6.5 m/s gallop, Stride's recovery, grip and tilt nets) come from
`trot_gallop_chain/` and `multi_net_policy_training/`. Rounds 3, 4 and 4.1 of the four larger networks feed no network of
the current build.

## Names

| name | meaning |
|---|---|
| `gallop.pt`, `gallop_lo.pt` (until version 6) | `gallop_3_to_6p5_ms.pt` (gallop band 3.05-6.5 m/s), `gallop_recovery_4p75_to_5p5_ms.pt` (its recovery net) |
| `slow_calm.pt`, `slow_shove.pt` (until version 6) | `slow_rolling_below_3_ms.pt` (below 3.05 m/s), `slow_shove_recovery_below_3_ms.pt` (below 3.05 m/s while the gyro reports a shove) |
| `stride_robust.pt`, `stride_sprint.pt` (until version 6) | `stride_robust_above_7_ms.pt`, `stride_sprint_above_7p5_ms.pt`; from version 9 named for their new band, `stride_robust_6_to_6p25_ms.pt` and `stride_sprint_above_6p25_ms.pt` (the training folders here keep the old band names) |
| script arguments `gallop` / `gallop_lo`, `calm` / `shove`, `robust` / `sprint` | the gallop, slow and Stride networks (scripts are kept as they ran) |
| `XTWC_*` variables | the wheel-speed limit ("wheel cap") settings |
| run names `wc34mr3_*`, `wc34r3_*` | round 3 (`1_round3_wheel_clip34`) |
| run names `wc34mr40_*`, `wc34r40_*` | round 4 (`2_round4_wheel_clip33`) |
| run names `wc34mr41_*`, `wc34r41_*` | round 4.1 (`3_round4p1_self_collision_x1p5`) |
| run names `r51_*` | round 5.1 (`4_round5p1_handover`) |
| "wc34" | a historical label; the limit is 35 rad/s |

Documents of earlier versions (`gallop_chain/`, `multi_net_policy_training/`) keep the old network names.
