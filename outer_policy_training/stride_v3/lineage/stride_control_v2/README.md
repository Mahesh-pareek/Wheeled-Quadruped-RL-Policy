# Stride Control V2

The earlier control, sprint, terrain and grip-classifier training that supplies the base for v3.

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control_v2**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [adapted_warm/](adapted_warm/README.md) | Sprint actor with thigh/calf/wheel output factors 1.1/1.2/1.45 folded into its final layer for further training |
| [control_training/](control_training/README.md) | Selected raw model 239 from the 240-update control stage, parameters and exact source snapshot |
| [control_warm/](control_warm/README.md) | Previous control model 399 export used to initialize terrain-aware control training |
| [data_generator_policy/](data_generator_policy/README.md) | Earlier candidate used to collect classifier observations; this is not the selected deployment policy |
| [gate/](gate/README.md) | Three traction classifiers, all 12,764 sampled histories, source-stream hashes, trajectory split and exact retraining verification |
| [prior_control/](prior_control/README.md) | Original it21 and it11 checkpoints, mixed-command stage 199 and control stage 399, with their warm starts and parameters |
| [sprint_training/](sprint_training/README.md) | Raw sprint model 599, learner parameters and exact source snapshot |
| [sprint_warm/](sprint_warm/README.md) | Scheduled it21 export used to initialize the sprint stage |
| [terrain_smoke/](terrain_smoke/README.md) | Raw terrain model 39, learner parameters and exact source snapshot |
| [terrain_smoke_export/](terrain_smoke_export/README.md) | Exact warm-start weight file consumed by the 400-update terrain stage |
| [terrain_training/](terrain_training/README.md) | Selected raw model 100 from the 400-update terrain stage, learner parameters and exact source snapshot |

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

# Stride control v2 training lineage

These files preserve the ancestry of the selected policy. Raw learner checkpoints and `params/` are retained separately from derived deployment bundles. Original training snapshots describe the stage at the time it ran; their historical READMEs are not the current policy report.

| Directory | Role |
| --- | --- |
| `prior_control/` | Original it21 and it11 checkpoints, mixed-command stage 199 and control stage 399, with their warm starts and parameters |
| `sprint_warm/` | Scheduled it21 export used to initialize the sprint stage |
| `sprint_training/` | Raw sprint model 599, learner parameters and exact source snapshot |
| `adapted_warm/` | Sprint actor with thigh/calf/wheel output factors 1.1/1.2/1.45 folded into its final layer for further training |
| `terrain_smoke/` | Raw terrain model 39, learner parameters and exact source snapshot |
| `terrain_smoke_export/` | Exact warm-start weight file consumed by the 400-update terrain stage |
| `terrain_training/` | Selected raw model 100 from the 400-update terrain stage, learner parameters and exact source snapshot |
| `control_warm/` | Previous control model 399 export used to initialize terrain-aware control training |
| `control_training/` | Selected raw model 239 from the 240-update control stage, parameters and exact source snapshot |
| `gate/` | Three traction classifiers, all 12,764 sampled histories, source-stream hashes, trajectory split and exact retraining verification |
| `data_generator_policy/` | Earlier candidate used to collect classifier observations; this is not the selected deployment policy |

The final bundle uses control model 239 with added integral gain 8, terrain model 100 without an added gain, sprint model 599 with output adaptation, and it11 model 600 with added gain 12. Export state and symmetry settings are preserved in `submission/experts/` and the bundle itself. `scripts/stride_control/verify_lineage.py` verifies actor tensors, warm-start hashes and training-source hashes against these records.

The folded warm-start actor is algebraically equivalent to output scaling. Floating-point operation order yields a maximum sampled difference of 1.15e-5 in its preserved fold check; the folded checkpoint's own tensors are verified exactly. Final deployment reconstruction is separately exact.

Optional TorchScript source-location records were removed from deployment archives, with 1,024-input exact action parity for each unique export. Raw learner tensors and parameter YAML files remain unchanged. Original and cleaned policy hashes are linked in `submission/verification/debug_strip.json`; training warm-start hashes refer to unchanged `final_weights.pt` files.

To rebuild the final policy from its saved expert and classifier weights, run `python scripts/stride_control/verify_package.py lineage/stride_control_v3/frozen_v2`. To retrain the gate, run `python scripts/stride_control/train_traction.py --dataset lineage/stride_control_v2/gate/dataset.npz --out analysis/reproduce_v2_gate`. Training PPO anew is not promised to be bitwise deterministic.
