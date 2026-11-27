# Gate

Three traction classifiers, all 12,764 sampled histories, source-stream hashes, trajectory split and exact retraining verification

## 01 — Where this fits

[Parent folder](../README.md) → **gate**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [rebuild_verification.json](rebuild_verification.json) | Recorded reconstruction checks. |
| [training.json](training.json) | Classifier training settings and recorded results. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
