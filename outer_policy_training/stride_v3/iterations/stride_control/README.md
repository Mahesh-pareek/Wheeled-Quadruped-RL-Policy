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
| [regularizer.py](regularizer.py) | Penalizes departure from a frozen teacher and inconsistency under left/right reflection during PPO training. |
| [rewards.py](rewards.py) | Training objectives and penalties. |
| [runner.py](runner.py) | Training or evaluation runner; inspect its entry point before execution. |
| [sprint.py](sprint.py) | Sprint actor support and confidence logic. |
| [surfaces.py](surfaces.py) | Training terrain and surface configuration. |
| [traction.py](traction.py) | Grip estimation and its use in the policy. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.

[Original detailed reference](https://github.com/platipusperry13/xterra-central/blob/d38256b3101e325fb989ae473565c5151772f811/iterations/stride_control/README.md) describes the complete historical
checkout. Its old paths and reported results are historical, not current PR #28
performance or instructions to run from this partial subtree.
