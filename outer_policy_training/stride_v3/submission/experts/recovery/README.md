# Recovery

Preserved recovery files within experts. Follow the file map below for the contents of this directory.

## 01 — Where this fits

[Parent folder](../README.md) → **recovery**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [agent.yaml](agent.yaml) | Saved learner or actor configuration. |
| [export.json](export.json) | Structured record: `activation`, `export`, `state`, `source_policy_sha256`, `source_weights_sha256`. |
| [training_deploy.yaml](training_deploy.yaml) | Saved configuration; retain the original keys and values for reproduction. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
