# Stride Control V2

The earlier control, sprint, terrain and grip-classifier training that supplies the base for v3.

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control_v2**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [adapted_warm/](adapted_warm/README.md) | Sprint actor with thigh/calf/wheel output factors 1.1/1.2/1.45 folded into its final layer for further training |
| [control_training/](control_training/README.md) | Selected raw model 239 from the 240-update control stage, parameters and exact source snapshot |
| [control_warm/](control_warm/README.md) | Previous control model 399 export used to initialize terrain-aware control training |
| [data_generator_policy/](data_generator_policy/README.md) | Earlier candidate used to collect classifier observations; this is not the selected deployment policy |
| [grip_classifiers/](grip_classifiers/README.md) | Three traction classifiers, all 12,764 sampled histories, source-stream hashes, trajectory split and exact retraining verification |
| [prior_control/](prior_control/README.md) | Original it21 and it11 checkpoints, mixed-command stage 199 and control stage 399, with their warm starts and parameters |
| [sprint_training/](sprint_training/README.md) | Raw sprint model 599, learner parameters and exact source snapshot |
| [sprint_warm/](sprint_warm/README.md) | Scheduled it21 export used to initialize the sprint stage |
| [terrain_smoke/](terrain_smoke/README.md) | Raw terrain model 39, learner parameters and exact source snapshot |
| [terrain_smoke_export/](terrain_smoke_export/README.md) | Exact warm-start weight file consumed by the 400-update terrain stage |
| [terrain_training/](terrain_training/README.md) | Selected raw model 100 from the 400-update terrain stage, learner parameters and exact source snapshot |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.

[Original detailed reference](https://github.com/platipusperry13/xterra-central/blob/d38256b3101e325fb989ae473565c5151772f811/lineage/stride_control_v2/README.md) describes the complete historical
checkout. Its old paths and reported results are historical, not current PR #28
performance or instructions to run from this partial subtree.
