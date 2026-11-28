# Stride Control V2

The training stages behind `policy/nets/stride_robust.pt` (prior control → control warm start → terrain smoke → terrain model 100) and the grip classifiers (`stride_grip_*.pt`).

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control_v2**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [control_warm/](control_warm/README.md) | Previous control model 399 export used to initialize terrain-aware control training |
| [data_generator_policy/](data_generator_policy/README.md) | Earlier candidate used to collect classifier observations; this is not the selected deployment policy |
| [grip_classifiers/](grip_classifiers/README.md) | Three traction classifiers, all 12,764 sampled histories, source-stream hashes, trajectory split and exact retraining verification |
| [prior_control/](prior_control/README.md) | Original it21 and it11 checkpoints, mixed-command stage 199 and control stage 399, with their warm starts and parameters |
| [terrain_smoke/](terrain_smoke/README.md) | Raw terrain model 39, learner parameters and exact source snapshot |
| [terrain_smoke_export/](terrain_smoke_export/README.md) | Exact warm-start weight file consumed by the 400-update terrain stage |
| [terrain_training/](terrain_training/README.md) | Selected raw model 100 from the 400-update terrain stage, learner parameters and exact source snapshot |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.
