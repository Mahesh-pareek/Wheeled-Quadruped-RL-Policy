# Initial sprint checkpoint before drive training

Initial model from the recorded training run; selected without smoke-stage updates

## 01 — Where this fits

[Parent folder](../README.md) → **sprint_initial_checkpoint**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [params/](params/README.md) | The exact learner and environment settings saved for this training stage. |
| [experiment.json](experiment.json) | Training-stage settings and starting-model reference; includes source checksums. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

## Additional inherited folders

- [source_snapshot/](source_snapshot/README.md): see its guide for contents and restoration.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.

Historical run identifiers: `2026-11-11_00-01-17_rigid_seed02_smoke40`.
