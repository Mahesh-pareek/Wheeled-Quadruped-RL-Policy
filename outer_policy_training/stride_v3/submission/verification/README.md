# Verification

Recorded checks of reconstruction, exported actions and training ancestry.

## 01 — Where this fits

[Parent folder](../README.md) → **verification**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [central_replay/](central_replay/README.md) | Recorded validation using the central robot and evaluation setup. |
| [replay/](replay/README.md) | Chronological observation recordings used to compare original and reconstructed policy actions. |
| [central_integration.json](central_integration.json) | Checks of the composed policy in the central robot integration. |
| [debug_strip.json](debug_strip.json) | Evidence that removing optional source-location metadata preserved exported actions. |
| [integration_jobs.json](integration_jobs.json) | Scenario definitions for central integration checks. |
| [raw_lineage.json](raw_lineage.json) | Recorded actor, warm-start and source-hash comparisons against original checkpoints. |
| [rebuild.json](rebuild.json) | Recorded comparison between saved and reconstructed policy actions. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.
