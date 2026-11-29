# Sprint seed with command and action adapter

Original v2 sprint with the selected generation-02 affine adapter; all bundle weight bytes preserved

## 01 — Where this fits

[Parent folder](../README.md) → **sprint_command_adapter_seed**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [deploy.yaml](deploy.yaml) | Deployment settings: observations, action scaling and control timing. |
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

## Files restored from COPIES

These files belong here but are stored once elsewhere. The restore command in
the Stride entry guide recreates them at these paths with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `agent.yaml` | [outer_policy_training/stride_v3/lineage/stride_control_v3/frozen_v2/agent.yaml](../frozen_v2/agent.yaml) |
