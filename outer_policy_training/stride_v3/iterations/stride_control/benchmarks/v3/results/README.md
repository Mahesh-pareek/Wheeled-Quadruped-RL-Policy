# Results

Measured outcomes grouped by the evaluation protocol that produced them.

## 01 — Where this fits

[Parent folder](../README.md) → **results**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [control_tracking/](control_tracking/README.md) | Control regression cases, including low and moderate forward commands and turning. |
| [sprint_qualification/](sprint_qualification/README.md) | Fine-step qualification, including fast flat runs and disturbance checks at 0.5 ms simulation steps. |
| [surfaces/](surfaces/README.md) | Recorded surface-friction stress tests, including ice and sand proxies. |
| [team_dash/](team_dash/README.md) | Fresh-seed dash checks at commands 7.5, 8.0 and 8.5 m/s using the historical team-derived evaluator. |
| [terrain/](terrain/README.md) | Recorded rough-ground recovery evaluation; read the case rows before interpreting the aggregate. |
| [lower_control_v2_reference.json](lower_control_v2_reference.json) | V2 reference measurements for lower-speed control comparisons. |
| [matched_v2_reference.json](matched_v2_reference.json) | V2 measurements under matched candidate-evaluation conditions. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.
