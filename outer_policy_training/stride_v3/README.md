# Stride v3

Stride v3's training and export code, and the training record of the Stride networks that `submission/final.pt`
still uses. Nothing here is needed to build or run `final.pt` (`policy/build.py` reads only `policy/nets/`); this
folder is how those networks were trained and how they can be retrained or re-exported.

## Which Stride networks `final.pt` uses

| network (`policy/nets/`) | used in `final.pt` | training record |
|---|---|---|
| `stride_pose.pt` | yes: crouch / pitch / roll commands | an export of the it11 model 600 checkpoint (`submission/experts/pose/`), no Stride training stage |
| `stride_robust.pt` | yes: from terrain_low up, blended into sprint | speed bands v4: [`../gallop_robust/`](../gallop_robust/README.md) (this folder's code + `../gallop_sprint/code.patch` + its `code.patch`); v3's was `lineage/`: prior control → control warm start → terrain smoke 39 → terrain model 100 |
| `stride_grip_{0,1,2}.pt` | yes: low grip caps robust's speed | `lineage/grip_classifiers/` (data from `data_generator_policy/`) |
| `stride_sprint.pt` | yes: from 7 m/s | this folder's code + [`../gallop_sprint/`](../gallop_sprint/README.md) (`code.patch`, `attitude.patch` for stage 03, stages, export) |
| `stride_nominal.pt`, `stride_recovery.pt`, `stride_sprint_conf_{0,1,2}.pt` | no (the gallop takes the nominal slot; recovery and the sprint gate are off) | not kept (see "What was left out") |

## Folders

| folder | what it holds |
|---|---|
| [iterations/stride_control/](iterations/stride_control/) | the training task: observations, rewards, commands, actor selection, benchmark suite definitions |
| [scripts/stride_control/](scripts/stride_control/README.md) | train, export (`export.py`), grip-classifier data and training, benchmarks |
| [xterra_loco/](xterra_loco/) | Stride's versions of the shared robot and deployment files |
| [lineage/](lineage/README.md) | the training stages behind `stride_robust.pt` and the grip classifiers: settings, saved source, experiment records |
| [submission/](submission/README.md) | Stride's own model card and actor settings (pose, robust); `router_build/` reads its yamls |

This folder is an overlay (added or changed files only) on the starter code, not a standalone checkout. To train,
lay it over a separate checkout of `main`, then restore the files stored once elsewhere:

```bash
bash scripts/restore_copies.sh outer_policy_training/stride_v3/   # from the repository root
```

To rebuild Stride on its own from `policy/nets/` (its actors and arbitration, without the team's outer routes):

```bash
python -I policy/split_stride.py join policy/nets /tmp/stride_v3.pt
```

## What was left out
The training records of the networks `final.pt` does not use (the control actor in the nominal slot, the original
sprint line, recovery and the sprint-confidence classifiers), the release's verification records, its partial
backtester copy, unit tests and recorded benchmark results. None of them is needed to retrain or re-export the
networks above.

## Files restored from COPIES

These files belong here but are stored once elsewhere; the restore command above recreates them with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `pyproject.toml` | [outer_policy_training/pyproject.toml](../pyproject.toml) |
| `requirements-eval.txt` | [outer_policy_training/backtester/requirements.txt](../backtester/requirements.txt) |
| `requirements.txt` | [outer_policy_training/requirements.txt](../requirements.txt) |
