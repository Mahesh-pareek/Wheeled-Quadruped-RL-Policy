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
| [policy.py](policy.py) | Actor and inference helpers used by this stage. |
| [runner.py](runner.py) | PPO runner configuration. |

## 03 — Reproduction

Use the complete original release for historical training. Copy a snapshot
only into an isolated reproduction checkout. The old README may describe a
three-actor ancestor or an unpromoted experiment; it does not describe the
five-actor Stride release or today’s combined team policy.

## Additional inherited folders

- [benchmarks/](benchmarks/README.md): see its guide for contents and restoration.

# MISC

Original source and historical README bytes are preserved. Their relative
links refer to the original repository layout. The stage experiment record
lists exact source hashes. Parent guides explain missing artifacts and renames.

## Files restored from COPIES

These files belong here but are stored once elsewhere. The restore command in
the Stride entry guide recreates them at these paths with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `__init__.py` | [outer_policy_training/stride_v3/iterations/stride_control/__init__.py](../../../../../../iterations/stride_control/__init__.py) |
| `events.py` | [outer_policy_training/stride_v3/lineage/stride_control_v2/control_training/source_snapshot/stride_control/events.py](../../../../control_training/source_snapshot/stride_control/events.py) |
| `observations.py` | [outer_policy_training/stride_v3/lineage/stride_control_v2/prior_control/control_checkpoint_399/source_snapshot/stride_control/observations.py](../../../control_checkpoint_399/source_snapshot/stride_control/observations.py) |
| `regularizer.py` | [outer_policy_training/stride_v3/iterations/stride_control/regularizer.py](../../../../../../iterations/stride_control/regularizer.py) |
| `rewards.py` | [outer_policy_training/stride_v3/lineage/stride_control_v2/prior_control/control_checkpoint_399/source_snapshot/stride_control/rewards.py](../../../control_checkpoint_399/source_snapshot/stride_control/rewards.py) |
