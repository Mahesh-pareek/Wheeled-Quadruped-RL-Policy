# Recovery Warm

Original v2 robust actor extracted as the recovery warm start

## 01 — Where this fits

[Parent folder](../README.md) → **recovery_warm**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [MODEL_CARD.md](MODEL_CARD.md) | Policy design, training, evaluation results and limitations. |
| [source.json](source.json) | Structured record: `source_bundle`, `source_bundle_sha256`, `expert`, `expert_source_policy_sha256`, `weights_sha256`. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
