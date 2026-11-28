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

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.

[Original detailed reference](https://github.com/platipusperry13/xterra-central/blob/d38256b3101e325fb989ae473565c5151772f811/lineage/stride_control_v2/prior_control/README.md) describes the complete historical
checkout. Its old paths and reported results are historical, not current PR #28
performance or instructions to run from this partial subtree.
