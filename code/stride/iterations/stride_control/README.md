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
