# Stride Control

The Stride policy implementation: observations enter the actors, selection logic combines their actions, and training rewards define the behaviour being learned.

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [benchmarks/](benchmarks/README.md) | Saved evaluation protocols and measurements used during Stride development. |
| [__init__.py](__init__.py) | Python package initialization; its filename is required for imports. |
| [commands.py](commands.py) | Training command generation. |
| [env_cfg.py](env_cfg.py) | Training task and environment configuration. |
| [events.py](events.py) | Environment resets and perturbations. |
| [observations.py](observations.py) | Inputs supplied to the actor during training or inference. |
| [payload.py](payload.py) | Payload configuration and perturbations. |
| [policy.py](policy.py) | Actor composition and action-selection implementation. |
| [recovery_terrain.py](recovery_terrain.py) | Training-only bump fields matching the scorecard's geometric family. |
| [regularizer.py](regularizer.py) | Python implementation. Main entry points: `PriorRegularizer`. |
| [rewards.py](rewards.py) | Training objectives and penalties. |
| [runner.py](runner.py) | Training or evaluation runner; inspect its entry point before execution. |
| [sprint.py](sprint.py) | Sprint actor support and confidence logic. |
| [surfaces.py](surfaces.py) | Training terrain and surface configuration. |
| [traction.py](traction.py) | Grip estimation and its use in the policy. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.

## Preserved detailed reference

The original reference below describes the historical checkout. Its relative
commands and artifact paths must be interpreted in that complete checkout.

# Stride Control v3

See [the current model card](../../submission/MODEL_CARD.md) for architecture,
training, results, collision reproduction, limitations and evaluation commands.
The policy is the frozen candidate 06 with unchanged weights. Complete selected
ancestry is in [lineage](../../lineage/stride_control_v3/README.md).

Current implementation: `policy.py`, `sprint.py`, `traction.py`, `env_cfg.py`,
`runner.py`, `commands.py`, `observations.py`, `rewards.py`, `regularizer.py`,
`events.py`, `surfaces.py`, `payload.py` and `recovery_terrain.py`.
Saved source snapshots take precedence over current training settings when
reproducing a historical stage. Runtime reconstruction uses the current source.
