# Lineage

The history of the starting models, training stages and selected actors that produced Stride v3.

## 01 — Training flow

1. **V2 base:** earlier control models → sprint training → terrain training;
   a separate control continuation and grip classifiers complete the base.
2. **V3 sprint branch:** frozen V2 → command adapter folded into the sprint actor
   → drive checkpoint 599 → focus refinement checkpoint 550 → push training
   → selected sprint checkpoint 400.
3. **V3 recovery branch:** V2 terrain actor → recovery smoke run → selected
   recovery checkpoint 200.
4. **Assembly:** retain V2 control, pose and robust actors; add the selected
   sprint and recovery actors, sprint-confidence classifiers and V2 grip models.

Drive and focus are intermediate training stages, not additional deployed actors.
The sprint and recovery branches are separate; numbering them as one chain would
misrepresent the training history.

## 02 — Contents

| Name | What it is for |
|---|---|
| [stride_control_v2/](stride_control_v2/README.md) | The earlier control, sprint, terrain and grip-classifier training that supplies the base for v3. |
| [stride_control_v3/](stride_control_v3/README.md) | Sprint refinement and a separate recovery-training branch, followed by confidence training and final assembly. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
