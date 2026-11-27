# Mixed-command training — checkpoint 199

The mixed-command continuation of it21: selected checkpoint 199, used to initialize control training.

## 01 — Where this fits

[Parent folder](../README.md) → **mixed_commands_checkpoint_199**.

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
