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

## 04 — Names and reconstruction

Stage names describe the actor and purpose. A smoke run is a short check of the
training/export pipeline. An adapter scales or offsets inputs and actions;
folding it incorporates that transformation into the actor’s weights. Checkpoint numbers identify saved
training iterations, not velocities. Export folders preserve the settings for a
warm start (the saved actor used to begin another training stage).

Python package/module names, raw checkpoint filenames and historical run IDs
remain unchanged: they are executable interfaces or recorded evidence.
The original snapshot READMEs remain historical documents; their parent guides
explain the version and original paths they refer to.

# MISC

[Path rename map](path_renames.json) lists old and new paths relative to the
Stride folder. Saved JSON/YAML evidence retains original paths. Resolve the
longest matching path prefix through this map to locate those records.
Timestamps and run names are never rewritten.

For historical reproduction, use the pinned original release in the Stride entry
guide with its original paths and scripts. To run the updated verification
scripts against a reconstructed tree, first bring in original raw artifacts,
move each old directory to its mapped name, then apply the current overlay.
Do not merge two existing stage directories or overwrite files. The COPIES
manifest restores duplicates to the new paths; it does not download raw weights
or classifier datasets from the original release.

| Original path | Current path |
|---|---|
| `lineage/stride_control_v3/drive599` | [lineage/stride_control_v3/sprint_drive_checkpoint_599](stride_control_v3/sprint_drive_checkpoint_599/README.md) |
| `lineage/stride_control_v3/drive599_export` | [lineage/stride_control_v3/sprint_drive_warm_start](stride_control_v3/sprint_drive_warm_start/README.md) |
| `lineage/stride_control_v3/focus550` | [lineage/stride_control_v3/sprint_refinement_checkpoint_550](stride_control_v3/sprint_refinement_checkpoint_550/README.md) |
| `lineage/stride_control_v3/focus550_export` | [lineage/stride_control_v3/sprint_refinement_warm_start](stride_control_v3/sprint_refinement_warm_start/README.md) |
| `lineage/stride_control_v3/search_seed02` | [lineage/stride_control_v3/sprint_folded_adapter_seed](stride_control_v3/sprint_folded_adapter_seed/README.md) |
| `lineage/stride_control_v3/seed_adapter` | [lineage/stride_control_v3/sprint_command_adapter_seed](stride_control_v3/sprint_command_adapter_seed/README.md) |
| `lineage/stride_control_v3/rigid_initial` | [lineage/stride_control_v3/sprint_initial_checkpoint](stride_control_v3/sprint_initial_checkpoint/README.md) |
| `lineage/stride_control_v3/rigid_initial_export` | [lineage/stride_control_v3/sprint_initial_warm_start](stride_control_v3/sprint_initial_warm_start/README.md) |
| `lineage/stride_control_v3/focus_smoke` | [lineage/stride_control_v3/sprint_refinement_smoke](stride_control_v3/sprint_refinement_smoke/README.md) |
| `lineage/stride_control_v3/focus_smoke_export` | [lineage/stride_control_v3/sprint_refinement_smoke_export](stride_control_v3/sprint_refinement_smoke_export/README.md) |
| `lineage/stride_control_v3/push_initial` | [lineage/stride_control_v3/sprint_push_initial_checkpoint](stride_control_v3/sprint_push_initial_checkpoint/README.md) |
| `lineage/stride_control_v3/push_initial_export` | [lineage/stride_control_v3/sprint_push_initial_warm_start](stride_control_v3/sprint_push_initial_warm_start/README.md) |
| `lineage/stride_control_v3/classifier` | [lineage/stride_control_v3/sprint_confidence_classifiers](stride_control_v3/sprint_confidence_classifiers/README.md) |
| `lineage/stride_control_v2/gate` | [lineage/stride_control_v2/grip_classifiers](stride_control_v2/grip_classifiers/README.md) |
| `lineage/stride_control_v2/prior_control/control_a` | [lineage/stride_control_v2/prior_control/control_checkpoint_399](stride_control_v2/prior_control/control_checkpoint_399/README.md) |
| `lineage/stride_control_v2/prior_control/it21_anchor_a` | [lineage/stride_control_v2/prior_control/mixed_commands_checkpoint_199](stride_control_v2/prior_control/mixed_commands_checkpoint_199/README.md) |
| `iterations/stride_control/benchmarks/v3/results/fine` | [iterations/stride_control/benchmarks/v3/results/sprint_qualification](../iterations/stride_control/benchmarks/v3/results/sprint_qualification/README.md) |
| `iterations/stride_control/benchmarks/v3/results/control` | [iterations/stride_control/benchmarks/v3/results/control_tracking](../iterations/stride_control/benchmarks/v3/results/control_tracking/README.md) |
| `iterations/stride_control/benchmarks/v3/results/team` | [iterations/stride_control/benchmarks/v3/results/team_dash](../iterations/stride_control/benchmarks/v3/results/team_dash/README.md) |
| `iterations/stride_control/benchmarks/v3/fine_jobs.json` | [iterations/stride_control/benchmarks/v3/sprint_qualification_jobs.json](../iterations/stride_control/benchmarks/v3/sprint_qualification_jobs.json) |
