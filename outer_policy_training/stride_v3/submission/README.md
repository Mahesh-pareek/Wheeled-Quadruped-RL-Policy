# Submission

Historical Stride model documentation, expert settings and verification evidence. The combined team submission lives at the repository root.

## 01 — Where this fits

[Parent folder](../README.md) → **submission**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [experts/](experts/README.md) | Saved settings for the individual actors used to assemble Stride. |
| [verification/](verification/README.md) | Recorded checks of reconstruction, exported actions and training ancestry. |
| [MODEL_CARD.md](MODEL_CARD.md) | Policy design, training, evaluation results and limitations. |
| [agent.yaml](agent.yaml) | Saved learner or actor configuration. |
| [manifest.json](manifest.json) | Artifact identity, assembly settings and source references. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
