# Historical training source

This directory preserves the implementation used by its parent training stage.
The experiment record lists original source hashes.

## 01 — Read in context

[Parent guide](../README.md) identifies the training stage.

## 02 — Contents

| Entry | Purpose |
|---|---|
| [commands.py](commands.py) | Commands sampled during this stage. |
| [env_cfg.py](env_cfg.py) | Stage-specific environment and reward configuration. |

## 03 — Reproduction

Use the complete original release for historical training. Copy a snapshot
only into an isolated reproduction checkout. The old README may describe a
three-actor ancestor or an unpromoted experiment; it does not describe the
five-actor Stride release or today’s combined team policy.

# MISC

Original source and historical README bytes are preserved. Their relative
links refer to the original repository layout. The stage experiment record
lists exact source hashes. Parent guides explain missing artifacts and renames.

## Files restored from COPIES

These files belong here but are stored once elsewhere. The restore command in
the Stride entry guide recreates them at these paths with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `__init__.py` | [outer_policy_training/stride_v3/iterations/stride_control/__init__.py](../../../../../iterations/stride_control/__init__.py) |
| `events.py` | [outer_policy_training/stride_v3/iterations/stride_control/events.py](../../../../../iterations/stride_control/events.py) |
| `observations.py` | [outer_policy_training/stride_v3/iterations/stride_control/observations.py](../../../../../iterations/stride_control/observations.py) |
| `payload.py` | [outer_policy_training/stride_v3/iterations/stride_control/payload.py](../../../../../iterations/stride_control/payload.py) |
| `policy.py` | [outer_policy_training/stride_v3/iterations/stride_control/policy.py](../../../../../iterations/stride_control/policy.py) |
| `regularizer.py` | [outer_policy_training/stride_v3/iterations/stride_control/regularizer.py](../../../../../iterations/stride_control/regularizer.py) |
| `rewards.py` | [outer_policy_training/stride_v3/iterations/stride_control/rewards.py](../../../../../iterations/stride_control/rewards.py) |
| `runner.py` | [outer_policy_training/stride_v3/iterations/stride_control/runner.py](../../../../../iterations/stride_control/runner.py) |
| `sprint.py` | [outer_policy_training/stride_v3/lineage/stride_control_v3/sprint_drive_checkpoint_599/source_snapshot/stride_control/sprint.py](../../../sprint_drive_checkpoint_599/source_snapshot/stride_control/sprint.py) |
| `surfaces.py` | [outer_policy_training/stride_v3/iterations/stride_control/surfaces.py](../../../../../iterations/stride_control/surfaces.py) |
| `traction.py` | [outer_policy_training/stride_v3/lineage/stride_control_v3/sprint_drive_checkpoint_599/source_snapshot/stride_control/traction.py](../../../sprint_drive_checkpoint_599/source_snapshot/stride_control/traction.py) |
