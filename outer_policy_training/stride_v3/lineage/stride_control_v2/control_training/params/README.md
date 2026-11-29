# Params

The exact learner and environment settings saved for this training stage.

## 01 — Where this fits

[Parent folder](../README.md) → **params**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [env.yaml](env.yaml) | Saved training environment and reward configuration. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.

## Files restored from COPIES

These files belong here but are stored once elsewhere. The restore command in
the Stride entry guide recreates them at these paths with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `agent.yaml` | [outer_policy_training/stride_v3/submission/experts/control/agent.yaml](../../../../submission/experts/control/agent.yaml) |
| `deploy.yaml` | [outer_policy_training/stride_v3/submission/experts/control/training_deploy.yaml](../../../../submission/experts/control/training_deploy.yaml) |
