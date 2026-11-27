# Stride Control V3

Sprint refinement and a separate recovery-training branch, followed by confidence training and final assembly.

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control_v3**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [classifier/](classifier/README.md) | New three-model confidence ensemble, sampled dataset, seeds, trajectory split and reports |
| [drive599/](drive599/README.md) | Model 599 from `2026-11-11_00-07-36_rigid_seed02_drive600` |
| [drive599_export/](drive599_export/README.md) | Exact warm start for the focus smoke |
| [focus550/](focus550/README.md) | Model 550 from `2026-11-11_00-34-08_focus_drive599_dt25_600` |
| [focus550_export/](focus550_export/README.md) | Exact warm start for the push smoke |
| [focus_smoke/](focus_smoke/README.md) | Model 0 from `2026-11-11_00-30-26_focus_drive599_dt25_smoke40` |
| [focus_smoke_export/](focus_smoke_export/README.md) | Exact warm start for the focus continuation |
| [frozen_v2/](frozen_v2/README.md) | Frozen v2 composition used as the base; includes control, pose, robust and original sprint actors |
| [push_initial/](push_initial/README.md) | Initial model from `2026-11-11_00-51-41_focus_push10_smoke40`; selected before smoke-stage updates |
| [push_initial_export/](push_initial_export/README.md) | Exact warm start for the final sprint stage |
| [recovery_smoke/](recovery_smoke/README.md) | Model 39 from `2026-11-11_01-55-26_recovery_terrain_smoke40` |
| [recovery_smoke_export/](recovery_smoke_export/README.md) | Exact warm start for terrain recovery training |
| [recovery_warm/](recovery_warm/README.md) | Original v2 robust actor extracted as the recovery warm start |
| [rigid_initial/](rigid_initial/README.md) | Initial model from `2026-11-11_00-01-17_rigid_seed02_smoke40`; selected without smoke-stage updates |
| [rigid_initial_export/](rigid_initial_export/README.md) | Exact weight file used to warm-start the drive stage |
| [search_seed02/](search_seed02/README.md) | Affine input/output maps folded into the sprint MLP; actor tensors verified against `seed_adapter` |
| [seed_adapter/](seed_adapter/README.md) | Original v2 sprint with the selected generation-02 affine adapter; all bundle weight bytes preserved |
| [selected_recovery/](selected_recovery/README.md) | Model 200 from `2026-11-11_02-04-57_recovery_terrain_600` |
| [selected_sprint/](selected_sprint/README.md) | Model 400 from `2026-11-11_00-55-31_focus_push10_600` |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.

## Preserved detailed reference

The original reference below describes the historical checkout. Its relative
commands and artifact paths must be interpreted in that complete checkout.

# Stride Control v3 training lineage

This directory retains only selected ancestors or inputs used to construct the
submitted composition. `../stride_control_v2/` retains the underlying v2 ancestry.
Saved run timestamps identify training runs; PPO iteration counts and parameters
come from each run's `params/` and `experiment.json`, not from a later configuration.

| Directory | Selected artifact and role |
|---|---|
| `frozen_v2/` | Frozen v2 composition used as the base; includes control, pose, robust and original sprint actors |
| `seed_adapter/` | Original v2 sprint with the selected generation-02 affine adapter; all bundle weight bytes preserved |
| `search_seed02/` | Affine input/output maps folded into the sprint MLP; actor tensors verified against `seed_adapter` |
| `rigid_initial/` | Initial model from `2026-11-11_00-01-17_rigid_seed02_smoke40`; selected without smoke-stage updates |
| `rigid_initial_export/` | Exact weight file used to warm-start the drive stage |
| `drive599/` | Model 599 from `2026-11-11_00-07-36_rigid_seed02_drive600` |
| `drive599_export/` | Exact warm start for the focus smoke |
| `focus_smoke/` | Model 0 from `2026-11-11_00-30-26_focus_drive599_dt25_smoke40` |
| `focus_smoke_export/` | Exact warm start for the focus continuation |
| `focus550/` | Model 550 from `2026-11-11_00-34-08_focus_drive599_dt25_600` |
| `focus550_export/` | Exact warm start for the push smoke |
| `push_initial/` | Initial model from `2026-11-11_00-51-41_focus_push10_smoke40`; selected before smoke-stage updates |
| `push_initial_export/` | Exact warm start for the final sprint stage |
| `selected_sprint/` | Model 400 from `2026-11-11_00-55-31_focus_push10_600` |
| `recovery_warm/` | Original v2 robust actor extracted as the recovery warm start |
| `recovery_smoke/` | Model 39 from `2026-11-11_01-55-26_recovery_terrain_smoke40` |
| `recovery_smoke_export/` | Exact warm start for terrain recovery training |
| `selected_recovery/` | Model 200 from `2026-11-11_02-04-57_recovery_terrain_600` |
| `classifier/` | New three-model confidence ensemble, sampled dataset, seeds, trajectory split and reports |

The final five actors are control model 239, pose it11 model 600, robust terrain
model 100, sprint model 400 and recovery model 200. The control/pose export gains
are 8/12; sprint/recovery/robust use no added integral gain. Actor network tensors
are checked against their selected raw model. The original grip classifier is
retained from v2; the new classifier is used for sprint confidence.

`scripts/stride_control/verify_v3.py` verifies all eight new warm starts, 106
saved v3 source files, six intermediate export/raw-checkpoint links, the folded
seed, five final actors, learner YAML bytes, physical contract and both classifier
ensembles. It also verifies v2's six warm starts and 60 training-source files.
Raw learner weights and parameter files are unchanged. Only optional source
locations were removed from the final TorchScript archive, with exact action
parity. The action/observation composition is documented in `../../submission/MODEL_CARD.md`.

The folded seed's historical action-parity bound is 3.8147e-6 for standing or
forward 7–9.5 m/s requests; it was a training warm start, not the deployed model.
The final saved composition reconstructs exactly. The final adapter's internal
command extrapolation is explicitly documented in the model card.
