# Prior Control

Original it21 and it11 checkpoints, mixed-command stage 199 and control stage 399, with their warm starts and parameters

## 01 — Where this fits

[Parent folder](../README.md) → **prior_control**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [control_checkpoint_399/](control_checkpoint_399/README.md) | The control-focused continuation: selected checkpoint 399, trained after mixed-command checkpoint 199. |
| [control_warm_export/](control_warm_export/README.md) | The export of mixed-command checkpoint 199 used to initialize the control-focused run. |
| [mixed_commands_checkpoint_199/](mixed_commands_checkpoint_199/README.md) | The mixed-command continuation of it21: selected checkpoint 199, used to initialize control training. |
| [references/](references/README.md) | Starting-model references used by the earlier control training. |
| [warm_start/](warm_start/README.md) | The gain-12 it21 export that initialized mixed-command training. |
| [manifest.json](manifest.json) | Artifact identity, assembly settings and source references. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.
