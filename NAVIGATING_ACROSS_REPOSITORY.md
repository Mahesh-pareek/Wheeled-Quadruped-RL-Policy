# Navigating across the repository

Where everything is, what it is for, and which folder to open for a given question. Paths are from the repo root.
The layout follows PR #28's: folders are named for what they hold, training stages are numbered in training order, and
byte-identical copies are stored once.

## Start here

| I want to… | Open |
|---|---|
| use the policy | `submission/final.pt` (TorchScript) with `submission/deploy.yaml`; what it is and cannot do: `submission/MODEL_CARD.md` |
| see how the policy is put together | `policy/README.md` (the tree of networks and switches), `policy/tree.py` (every number in `SETTINGS`) |
| rebuild `final.pt` and check it | `python -I policy/build.py /tmp/out --check submission/final.pt` (prints the largest action difference, 0) |
| know where a network was trained | the table in `policy/README.md`, then the training folder it names (below) |
| see the sim-to-real risks and their fixes | `risk_fixes/RISK_REGISTER.md`; re-create the risk videos with `risk_fixes/eval/reproduce.sh` |
| retrain a stage | its folder's `README.md`: parent checkpoint, exact settings, command |
| look up an experiment name (`it21b`, `hw_g`, `rf4_b6`, …) | [Names](#names) below |
| find a file that seems missing | `COPIES.tsv` (byte-identical copies are stored once; `bash scripts/restore_copies.sh [folder]` puts them back) |

## What `final.pt` is made of

```
final.pt
└─ CommandRamp > InputClip ............................................... policy/blocks.py
   └─ SlowOrStride: slow net below 2.0 m/s, Stride v3 above 2.5 m/s, and for reverse and pose
      ├─ slow net ......................................................... policy/nets/slow.pt
      │     trained in slow_net/ (5 stages)
      └─ Stride v3 (11 networks) ........................................... policy/nets/stride_*.pt
            nominal and sprint retrained in risk_fixes/ (the sprint's parent: motor_curve_sprint/);
            the other nine as released, trained with stride_v3/
```
The switching rules hold no trained weights; they are all in `policy/blocks.py`.

## Top-level folders

| path | what it is |
|---|---|
| `submission/` | what is evaluated: `final.pt`, `final_weights.pt` (nominal actor) and `final_weights_sprint.pt` (sprint actor) as training checkpoints, `deploy.yaml`, `agent.yaml`, `MODEL_CARD.md`, `GLOSSARY.md` |
| `policy/` | the policy's source: `nets/` (each network once), `blocks.py` (switching), `tree.py` (layout and settings), `build.py` (rebuild and check), `split.py` (`final.pt` into `nets/`) |
| `risk_fixes/` | PR #31: the risk register, the retraining of the sprint and nominal actors (`training/`), `swap.py` (`build/`), the risk suite, its terrains, read-outs and results (`eval/`), tests |
| `motor_curve_sprint/` | PR #27: the sprint trained on the measured motor curve and mixed surfaces (`training/`), its back-tests (`eval/`), hardware assumptions, PR #17's model card |
| `slow_net/` | the slow net's five stages in training order ([`slow_net/README.md`](slow_net/README.md)); `rebuild_tree.sh <stage>` rebuilds a stage's exact code and checks it against its `TREE.sha256` |
| `router_build/` | how PR #17 first joined the slow net and Stride v3 into one file (`build/`, `inputs/`); `policy/` now does the same with identical actions |
| `stride_v3/` | Stride v3's training code as an overlay on the starter code, with `lineage/` (per-stage configs and source snapshots) and `submission/` (its model card and experts) |
| `arena/` | PR #17's arena levels and scorer |
| `backtester/` | the evaluation package the arena runs (the numbers in the model card use PR #22's back-tester instead) |
| `iterations/` | training code of the slow net's chain, one folder per experiment ([`iterations/README.md`](iterations/README.md)) |
| `scripts/` | starter scripts (training, evaluation, `sim2sim_mujoco_dhav1w.py`, `export_final.py`), `chain/chain_stage.sh` (the slow net's chain), `restore_copies.sh` |
| `xterra_loco/` | the starter code: robot model (`mjlab/assets/dhav1w/`), runner, task configs, rewards, terrains |
| `COPIES.tsv` | files stored once: each removed copy, its sha256 and the kept file it equals |
| `README.md`, `xTerra Robotics.pdf`, `docs/`, `TEST.md`, `licenses/` | the organisers' starter material: problem statement, reading list, contract |

## Lineages

**Slow net** (`slow_net/`), each stage warm-started from the one before:
```
01_legs_only_mixed_terrain_joint_limits → 02_legs_only_yaw_fix → 03_wheels_chain_end
→ 04_spike_thigh_clearance → 05_stronger_pushes  (exported as policy/nets/slow.pt)
```

**Stride v3** (`stride_v3/`): starts from the earlier it11_b and it21 checkpoints, then its own control, sprint,
terrain, robust and recovery stages (`lineage/stride_control_v2/`, `lineage/stride_control_v3/`); released as PR #14.

**Sprint actor**: Stride v3's sprint → `motor_curve_sprint/` (PR #27: hw_g → r3_a → r4_e → r6_a, measured motor curve
and mixed surfaces) → `risk_fixes/` (PR #31: rf1_s1 → rf2_s3, posture, wheels-down and speed-margin terms); exported as
`policy/nets/stride_sprint.pt`.

**Nominal actor**: Stride v3's nominal → `risk_fixes/` (PR #31: baseline_warm → rf1_b1 → rf2_b3 → rf3_b5 → rf4_b6,
carving lanes, curb terrain, same-side wheel clearance); exported as `policy/nets/stride_nominal.pt`.

## Names

Folders are named for what they hold. Older documents, logs, PR comments and saved configs use the run names; this
maps them.

| old name | folder |
|---|---|
| v5lim | `slow_net/01_legs_only_mixed_terrain_joint_limits/` |
| v6w5 | `slow_net/02_legs_only_yaw_fix/` |
| it21b | `slow_net/03_wheels_chain_end/` |
| spike600 | `slow_net/04_spike_thigh_clearance/` |
| spikepush600 | `slow_net/05_stronger_pushes/` |
| `legs_only/README.md`, `VERSIONS.md` | `slow_net/LEGS_ONLY_STAGES.md`, `slow_net/LEGS_ONLY_HISTORY.md` |
| `router_v2/` | `router_build/` |
| `stride_v3_training/` | `stride_v3/` |
| `stride_hwfaith/`, stride-hwfaith, hwfaith | `motor_curve_sprint/` (PR #27) |
| `riskfix/`, riskfix | `risk_fixes/` (PR #31) |
| F2 router | the slow net + Stride v3 tree in `policy/` (PR #17) |

Code folders keep their experiment names (`iterations/it10_heading/`, `it16_sprint/`, …, and
`stride_v3/iterations/stride_control/`) because every saved `params/env.yaml` imports them by path. On the cluster the
PR #31 tools still sit at `iterations/riskfix/` (the paths inside `risk_fixes/training/hpc/` are the cluster's), and
the branch names (`riskfix/version-1`, `stride-hwfaith/version-1`) are unchanged.

## Files that seem to be missing

Byte-identical copies inside the training records (`slow_net/`, `stride_v3/lineage/`, `stride_v3/submission/`, and
the `runs/` folders of `motor_curve_sprint/training/` and `risk_fixes/training/`) are stored once and listed in
`COPIES.tsv`. The kept copy is always another record, never live code, so a later code edit cannot break a restore.
Code that is run (`iterations/`, `stride_v3/iterations/`, `motor_curve_sprint/training/iterations/`, `scripts/`,
`xterra_loco/`, the eval suites and terrains) is never deduplicated.

- `bash scripts/restore_copies.sh` puts every copy back and checks each against its sha256; with a folder (for example
  `stride_v3/`) it restores only that folder; `--clean` takes them out again;
- `slow_net/rebuild_tree.sh` reads `COPIES.tsv` itself and needs no restore;
- Stride's `stride_v3/scripts/stride_control/verify_lineage.py` needs `bash scripts/restore_copies.sh stride_v3/` first.
