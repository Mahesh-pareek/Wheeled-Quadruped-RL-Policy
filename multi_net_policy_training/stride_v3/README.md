# Stride v3

Stride v3's training and export code, and the training record of the Stride networks that `submission/final.pt`
still uses. Nothing here is needed to build or run `final.pt` (`final_policy/build.py` reads only `final_policy/nets/`); this
folder is how those networks were trained and how they can be retrained or re-exported.

## Which Stride networks `final.pt` uses

| network (`final_policy/nets/`) | used in `final.pt` | training record |
|---|---|---|
| pose actor | no (not shipped) | an export of the it11 model 600 checkpoint (`stride_v3_release/experts/pose/`), no Stride training stage |
| `stride_robust_6_to_6p25_ms.pt` | yes: from terrain_low up, blended into sprint | [`../gallop_robust/`](../gallop_robust/README.md) (this folder's code + `../gallop_sprint/code.patch` + its `code.patch`), retrained under the wheel-speed cap in `wheel_limit_chain/`. Stride v3's own robust actor is `lineage/` stage 07 (not in `final.pt`) |
| `stride_grip_{0,1,2}.pt` | yes: low grip caps robust's speed | `lineage/grip_classifiers/` (data from its `data_generator_policy/`) |
| `stride_sprint_above_6p25_ms.pt` | yes: the sprint | this folder's code + [`../gallop_sprint/`](../gallop_sprint/README.md) (`code.patch`, stages, export), retrained under the wheel-speed cap in `wheel_limit_chain/` |
| `stride_recovery.pt` | yes: blended in above 7 m/s while the sprint guard (tilt, gyro or attitude-filter innovation) trips; its confidence trigger is off | the Stride v3 release, unchanged; its training record is not kept (see "What was left out") |
| control actor, sprint-confidence classifiers | no (the gallop takes the nominal slot; both confidence thresholds are -1) | not shipped in `final_policy/nets/` and not kept |

## Folders

| folder | what it holds |
|---|---|
| [iterations/stride_control/](iterations/stride_control/) | the training task: observations, rewards, commands, actor selection, benchmark suite definitions |
| [scripts/stride_control/](scripts/stride_control/README.md) | train, export (`export.py`), grip-classifier data and training, benchmarks |
| [xterra_loco/](xterra_loco/) | Stride's versions of the shared robot and deployment files |
| [lineage/](lineage/README.md) | the training stages behind Stride v3's robust actor and the grip classifiers: settings, saved source, experiment records |
| [stride_v3_release/](stride_v3_release/README.md) | Stride v3's own release package: model card and actor settings (pose, robust) |

This folder is an overlay (added or changed files only) on the starter code, not a standalone checkout. To train,
lay it over a separate checkout of `main`, then restore the files stored once elsewhere:

```bash
bash scripts/restore_copies.sh multi_net_policy_training/stride_v3/   # from the repository root
```

## What was left out
The training records of the networks `final.pt` does not use (the control actor in the nominal slot, the original
sprint line, the sprint-confidence classifiers, and the recovery actor's training; the recovery actor itself ships as released), the release's verification records, its partial
backtester copy, unit tests and recorded benchmark results. None of them is needed to retrain or re-export the
networks above.

## Files restored from COPIES

These files belong here but are stored once elsewhere; the restore command above recreates them with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `pyproject.toml` | [multi_net_policy_training/pyproject.toml](../pyproject.toml) |
| `requirements-eval.txt` | [testers/backtester/backtester/requirements.txt](../../testers/backtester/backtester/requirements.txt) |
| `requirements.txt` | [multi_net_policy_training/requirements.txt](../requirements.txt) |
