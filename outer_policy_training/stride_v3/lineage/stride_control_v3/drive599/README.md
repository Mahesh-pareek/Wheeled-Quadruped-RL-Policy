# Sprint drive training — checkpoint 599

Model 599 from `2026-11-11_00-07-36_rigid_seed02_drive600`

This stage trained the sprint actor with a rigid payload. Checkpoint 599 was exported to initialize the focus stage. The saved experiment records a 9.5 m/s command cap; that is a training setting, not a measured achieved speed.

## 01 — Where this fits

[Parent folder](../README.md) → **drive599**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [params/](params/README.md) | The exact learner and environment settings saved for this training stage. |
| [source_snapshot/](source_snapshot/) | A copy of the implementation used when this stage ran. These files document historical training, not the current deployed policy. |
| [experiment.json](experiment.json) | Training-stage settings and starting-model reference; includes source checksums. |

## 03 — How to use this folder

Read the stage description first, then its saved settings and experiment records.
Source snapshots explain what ran at that time. A saved path or checkpoint name
is a historical identifier, not evidence that the raw weights are present here.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
