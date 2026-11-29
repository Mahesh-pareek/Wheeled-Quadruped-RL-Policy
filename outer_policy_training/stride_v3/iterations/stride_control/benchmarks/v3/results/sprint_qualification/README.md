# Sprint qualification results

Fine-step qualification, including fast flat runs and disturbance checks at 0.5 ms simulation steps.

## 01 — Where this fits

[Parent folder](../README.md) → **sprint_qualification**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [metadata.json](metadata.json) | Evaluation conditions, policy identity and simulator/source versions. |
| [runs.jsonl](runs.jsonl) | One recorded result per line; use the matching metadata for conditions and policy identity. |
| [summary.json](summary.json) | Aggregated outcomes from the recorded cases; read alongside metadata and individual results. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.
