# Selected Recovery

Model 200 from the recorded training run

## 01 — Where this fits

[Parent folder](../README.md) → **selected_recovery**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [experiment.json](experiment.json) | Training-stage settings and starting-model reference; includes source checksums. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

## Additional inherited folders

- [params/](params/README.md): see its guide for contents and restoration.
- [source_snapshot/](source_snapshot/README.md): see its guide for contents and restoration.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.

Historical run identifiers: `2026-11-11_02-04-57_recovery_terrain_600`.
