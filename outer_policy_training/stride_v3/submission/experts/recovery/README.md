# Recovery

Settings for the disturbance-recovery actor, selected from recovery checkpoint 200.

## 01 — Where this fits

[Parent folder](../README.md) → **recovery**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [agent.yaml](agent.yaml) | Saved learner or actor configuration. |
| [export.json](export.json) | How this actor was exported, including source checkpoint and inference settings. |
| [training_deploy.yaml](training_deploy.yaml) | The actor’s original training deployment contract, retained for exact comparison. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.
