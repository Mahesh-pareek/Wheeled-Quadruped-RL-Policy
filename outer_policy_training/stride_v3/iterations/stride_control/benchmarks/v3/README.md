# V3

Protocols, release checks and recorded results supporting the original Stride v3 selection.

## 01 — Where this fits

[Parent folder](../README.md) → **v3**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [results/](results/README.md) | Measured outcomes grouped by the evaluation protocol that produced them. |
| [control_jobs.json](control_jobs.json) | Command and scenario definitions for control regression tests. |
| [sprint_qualification_jobs.json](sprint_qualification_jobs.json) | Command and scenario definitions for fine-step sprint qualification. |
| [lower_control_parity.json](lower_control_parity.json) | Checks that lower-speed behaviour matches the retained controller. |
| [portable_check.json](portable_check.json) | Recorded portability and exported-policy interface checks. |
| [reconstruction.json](reconstruction.json) | Recorded reconstruction comparison for the assembled candidate. |
| [release_gate.json](release_gate.json) | Acceptance checks used when deciding whether to select this release. |
| [review.json](review.json) | Recorded review of the candidate and its evaluation evidence. |
| [surface_suite.json](surface_suite.json) | Test-case definitions for the surface-friction stress suite. |
| [team_policy.json](team_policy.json) | Policy description used by the historical team-derived evaluation. |
| [terrain_suite.json](terrain_suite.json) | Test-case definitions for the terrain recovery suite. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.
