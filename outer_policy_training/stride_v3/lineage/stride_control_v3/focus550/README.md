# Sprint refinement — checkpoint 550

Model 550 from `2026-11-11_00-34-08_focus_drive599_dt25_600`

This stage refined the drive actor through a short initialization run. Its saved settings increase the anchor penalty (keeping the actor close to its starting behaviour), reduce exploration and use straight-command lanes. Checkpoint 550 then initialized push training. The saved campaign variables still carry a smoke-stage iteration setting; use the preserved run identity and learner parameters rather than treating that field as the full continuation length.

## 01 — Where this fits

[Parent folder](../README.md) → **focus550**.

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
