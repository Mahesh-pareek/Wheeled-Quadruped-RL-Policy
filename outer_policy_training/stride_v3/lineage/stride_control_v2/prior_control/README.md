# Prior Control

Original it21 and it11 checkpoints, mixed-command stage 199 and control stage 399, with their warm starts and parameters

## 01 — Where this fits

[Parent folder](../README.md) → **prior_control**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [control_a/](control_a/README.md) | Preserved control a files within prior control. Follow the file map below for the contents of this directory. |
| [control_warm_export/](control_warm_export/README.md) | Preserved control warm export files within prior control. Follow the file map below for the contents of this directory. |
| [it21_anchor_a/](it21_anchor_a/README.md) | Preserved it21 anchor a files within prior control. Follow the file map below for the contents of this directory. |
| [references/](references/README.md) | Starting-model references used by the earlier control training. |
| [warm_start/](warm_start/README.md) | Preserved warm start files within prior control. Follow the file map below for the contents of this directory. |
| [manifest.json](manifest.json) | Artifact identity, assembly settings and source references. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.

## Preserved detailed reference

The original reference below describes the historical checkout. Its relative
commands and artifact paths must be interpreted in that complete checkout.

# Selected-policy training lineage

The preserved source checkpoints and parameters reconstruct the selected submission. Hashes are in `manifest.json`. No identifying machine paths or account data are needed to load them.

- `references/it21/`: original fast-running source checkpoint and learner parameters.
- `references/it11/`: original pose-control source checkpoint and learner parameters.
- `warm_start/`: exact gain-12 export used to initialize the 200-update mixed-command stage.
- `it21_anchor_a/`: saved model 199, untouched learner parameters, exact training-source snapshot and its hashes. Teacher coefficient 0.2; symmetry coefficient 0.1; 2,048 environments; 200 PPO updates.
- `control_warm_export/`: exact exported checkpoint used to initialize the control-focused stage. Its hash matches `control_a/experiment.json`.
- `control_a/`: selected model 399, untouched learner parameters, exact training-source snapshot and its hashes. Teacher coefficient 0.05; symmetry coefficient 0.1; 2,048 environments; 400 PPO updates.

The snapshots preserve the code used for each stage. Later inference and benchmark changes live in the current `iterations/stride_control/` and `scripts/stride_control/` directories. Copy a snapshot only into a new isolated reproduction checkout; preserve existing experiments.

The new control actor is tensor-identical to `control_a/model_399.pt`. Export removes optimizer state and adds deterministic inference wrappers. The composite checkpoint is therefore a derived expert bundle, not a byte-identical copy of one PPO run. Each original learner configuration remains separately available. Rebuild commands and the complete deployment contract are in `submission/MODEL_CARD.md` at the repository root.

Rebuilding all three experts from these original checkpoints, then composing them, was compared against the exact tested TorchScript on 1,024 sequential inputs. See `submission/rebuild_verification.json` for the result. Training from scratch can still differ because GPU simulation and learning are not promised to be bitwise deterministic.
