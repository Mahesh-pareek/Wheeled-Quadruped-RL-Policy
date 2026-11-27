# Verification

Recorded checks of reconstruction, exported actions and training ancestry.

## 01 — Where this fits

[Parent folder](../README.md) → **verification**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [central_replay/](central_replay/README.md) | Preserved central replay files within verification. Follow the file map below for the contents of this directory. |
| [replay/](replay/README.md) | Preserved replay files within verification. Follow the file map below for the contents of this directory. |
| [central_integration.json](central_integration.json) | Structured record: `tests_passed`, `runtime_and_evaluator_match_frozen_source`, `backtester_sources_match`, `nominal_fine_step_reproduced_exactly`, `three_team_speed_runs_reproduced_exactly`. |
| [debug_strip.json](debug_strip.json) | Structured record. |
| [integration_jobs.json](integration_jobs.json) | Structured record. |
| [raw_lineage.json](raw_lineage.json) | Structured record: `policy_sha256`, `weights_sha256`, `experts`, `stages`, `v2_ancestry`. |
| [rebuild.json](rebuild.json) | Structured record: `samples`, `max_action_error`, `reset_cycles`, `finite_outputs`, `cpu_threads`. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
