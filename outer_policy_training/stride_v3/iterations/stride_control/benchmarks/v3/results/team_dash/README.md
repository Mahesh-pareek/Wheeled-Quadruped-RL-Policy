# Team-derived dash results

Fresh-seed dash checks at commands 7.5, 8.0 and 8.5 m/s using the historical team-derived evaluator.

## 01 — Where this fits

[Parent folder](../README.md) → **team_dash**.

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
