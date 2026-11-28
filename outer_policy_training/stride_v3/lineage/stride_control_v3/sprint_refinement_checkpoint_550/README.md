# Sprint refinement — checkpoint 550

Model 550 from the recorded training run

This stage refined the drive actor through a short initialization run. Its saved settings increase the anchor penalty (keeping the actor close to its starting behaviour), reduce exploration and use straight-command lanes. Checkpoint 550 then initialized push training. The saved campaign variables still carry a smoke-stage iteration setting; use the preserved run identity and learner parameters rather than treating that field as the full continuation length.

## 01 — Where this fits

[Parent folder](../README.md) → **sprint_refinement_checkpoint_550**.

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

## Additional inherited folders

- [source_snapshot/](source_snapshot/README.md): see its guide for contents and restoration.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.

Historical run identifiers: `2026-11-11_00-34-08_focus_drive599_dt25_600`.
