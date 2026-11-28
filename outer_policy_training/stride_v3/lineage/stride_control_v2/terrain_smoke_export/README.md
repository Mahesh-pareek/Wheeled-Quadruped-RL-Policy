# Terrain Smoke Export

Exact warm-start weight file consumed by the 400-update terrain stage

## 01 — Where this fits

[Parent folder](../README.md) → **terrain_smoke_export**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [deploy.yaml](deploy.yaml) | Deployment settings: observations, action scaling and control timing. |
| [manifest.json](manifest.json) | Artifact identity, assembly settings and source references. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

## Files restored from COPIES

These files belong here but are stored once elsewhere. The restore command in
the Stride entry guide recreates them at these paths with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `agent.yaml` | [outer_policy_training/stride_v3/lineage/stride_control_v2/terrain_smoke/params/agent.yaml](../terrain_smoke/params/agent.yaml) |
