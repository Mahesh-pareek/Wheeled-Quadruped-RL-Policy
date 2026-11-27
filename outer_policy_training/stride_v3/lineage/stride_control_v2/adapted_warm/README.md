# Adapted Warm

Sprint actor with thigh/calf/wheel output factors 1.1/1.2/1.45 folded into its final layer for further training

## 01 — Where this fits

[Parent folder](../README.md) → **adapted_warm**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [agent.yaml](agent.yaml) | Saved learner or actor configuration. |
| [deploy.yaml](deploy.yaml) | Deployment settings: observations, action scaling and control timing. |
| [fold_verification.json](fold_verification.json) | Checks that an adapter folded into network weights preserves actions. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
