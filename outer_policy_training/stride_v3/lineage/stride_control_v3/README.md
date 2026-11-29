# Stride Control V3

Sprint refinement and a separate recovery-training branch, followed by confidence training and final assembly.

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control_v3**.

## 02 — Contents

The sprint sequence is listed first, followed by the separate recovery branch
and confidence training. Exports pass weights between stages; they are not new
training runs.

| Name | What it is for |
|---|---|
| [frozen_v2/](frozen_v2/README.md) | Frozen v2 composition used as the base; includes control, pose, robust and original sprint actors |
| [sprint_command_adapter_seed/](sprint_command_adapter_seed/README.md) | Original v2 sprint with the selected generation-02 scaling/offset adapter |
| [sprint_folded_adapter_seed/](sprint_folded_adapter_seed/README.md) | Input/output scaling incorporated into the sprint network; weights checked against `sprint_command_adapter_seed` |
| [sprint_initial_checkpoint/](sprint_initial_checkpoint/README.md) | Initial model from the recorded training run; selected without smoke-stage updates |
| [sprint_initial_warm_start/](sprint_initial_warm_start/README.md) | Exact weight file used to warm-start the drive stage |
| [sprint_drive_checkpoint_599/](sprint_drive_checkpoint_599/README.md) | Model 599 from the recorded training run |
| [sprint_drive_warm_start/](sprint_drive_warm_start/README.md) | Exact warm start for the focus smoke |
| [sprint_refinement_smoke/](sprint_refinement_smoke/README.md) | Model 0 from the recorded training run |
| [sprint_refinement_smoke_export/](sprint_refinement_smoke_export/README.md) | Exact warm start for the focus continuation |
| [sprint_refinement_checkpoint_550/](sprint_refinement_checkpoint_550/README.md) | Model 550 from the recorded training run |
| [sprint_refinement_warm_start/](sprint_refinement_warm_start/README.md) | Exact warm start for the push smoke |
| [sprint_push_initial_checkpoint/](sprint_push_initial_checkpoint/README.md) | Initial model from the recorded training run; selected before smoke-stage updates |
| [sprint_push_initial_warm_start/](sprint_push_initial_warm_start/README.md) | Exact warm start for the final sprint stage |
| [selected_sprint/](selected_sprint/README.md) | Model 400 from the recorded training run |
| [recovery_warm/](recovery_warm/README.md) | Original v2 robust actor extracted as the recovery warm start |
| [recovery_smoke/](recovery_smoke/README.md) | Model 39 from the recorded training run |
| [recovery_smoke_export/](recovery_smoke_export/README.md) | Exact warm start for terrain recovery training |
| [selected_recovery/](selected_recovery/README.md) | Model 200 from the recorded training run |
| [sprint_confidence_classifiers/](sprint_confidence_classifiers/README.md) | New three-model confidence ensemble, sampled dataset, seeds, trajectory split and reports |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.

[Original detailed reference](https://github.com/platipusperry13/xterra-central/blob/d38256b3101e325fb989ae473565c5151772f811/lineage/stride_control_v3/README.md) describes the complete historical
checkout. Its old paths and reported results are historical, not current PR #28
performance or instructions to run from this partial subtree.

Historical run identifiers: `2026-11-11_00-07-36_rigid_seed02_drive600`, `2026-11-11_00-34-08_focus_drive599_dt25_600`, `2026-11-11_00-30-26_focus_drive599_dt25_smoke40`, `2026-11-11_00-51-41_focus_push10_smoke40`, `2026-11-11_01-55-26_recovery_terrain_smoke40`, `2026-11-11_00-01-17_rigid_seed02_smoke40`, `2026-11-11_02-04-57_recovery_terrain_600`, `2026-11-11_00-55-31_focus_push10_600`.
