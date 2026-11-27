# V3

Preserved v3 files within benchmarks. Follow the file map below for the contents of this directory.

## 01 — Where this fits

[Parent folder](../README.md) → **v3**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [results/](results/README.md) | Preserved results files within v3. Follow the file map below for the contents of this directory. |
| [control_jobs.json](control_jobs.json) | Structured record. |
| [fine_jobs.json](fine_jobs.json) | Structured record. |
| [lower_control_parity.json](lower_control_parity.json) | Structured record: `inputs`, `maximum_action_error`, `command_range`, `reference`, `candidate_sha256`. |
| [portable_check.json](portable_check.json) | Structured record: `rebuild_inputs`, `maximum_action_error`, `portable_simulation_smoke`, `policy_sha256`, `note`. |
| [reconstruction.json](reconstruction.json) | Structured record: `inputs`, `maximum_action_error`, `active_recovery_inputs`, `sequences`, `policy_sha256`. |
| [release_gate.json](release_gate.json) | Structured record: `purpose`, `safety`, `speed`, `fixed_suites`, `mission`. |
| [review.json](review.json) | Structured record: `status`, `policy_sha256`, `safety_runs`, `safety_failures`, `suites`. |
| [surface_suite.json](surface_suite.json) | Structured record: `name`, `schema_version`, `notes`, `terrain_gate_min_pass_rate`, `scenarios`. |
| [team_policy.json](team_policy.json) | Structured record: `v3`. |
| [terrain_suite.json](terrain_suite.json) | Structured record: `name`, `schema_version`, `split`, `tier`, `terrain_gate_min_pass_rate`. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
