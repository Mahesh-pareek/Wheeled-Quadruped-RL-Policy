# Lineage

The training stages behind the Stride networks that `submission/final.pt` still uses, the grip classifiers
(`policy/nets/grip_classifier_*.pt`, named `stride_grip_*.pt` before 3 Dec), and behind speed bands v3's robust actor (speed bands v4's `policy/nets/stride_robust.pt`
was trained in `../../gallop_robust/`).

1. **Prior control** (`prior_control/`): from the it21 model 1400 and it11 model 600 checkpoints, a mixed-command
   stage (model 199) and a control stage (model 399).
2. **Control warm start** (`control_warm/`): the model 399 export that starts terrain training.
3. **Terrain** (`terrain_smoke/` model 39, its export `terrain_smoke_export/`, then `terrain_training/` model 100):
   the robust actor.
4. **Grip classifiers** (`grip_classifiers/`): three traction classifiers trained on histories collected with
   `data_generator_policy/`.

| folder | what it holds |
|---|---|
| [prior_control/](prior_control/README.md) | the it21 and it11 checkpoints, mixed-command stage 199 and control stage 399, with their warm starts and parameters |
| [control_warm/](control_warm/README.md) | the control model 399 export that starts terrain-aware control training |
| [terrain_smoke/](terrain_smoke/README.md) | raw terrain model 39, learner parameters and exact source snapshot |
| [terrain_smoke_export/](terrain_smoke_export/README.md) | the exact warm-start weight file the 400-update terrain stage loaded |
| [terrain_training/](terrain_training/README.md) | the selected raw model 100 of the 400-update terrain stage (`stride_robust.pt`), learner parameters and source snapshot |
| [data_generator_policy/](data_generator_policy/README.md) | an earlier candidate used to collect the classifier observations; not a deployed policy |
| [grip_classifiers/](grip_classifiers/README.md) | the three traction classifiers, their 12,764 sampled histories, source-stream hashes, trajectory split and retraining check |

Each stage folder has its saved settings (`params/`), experiment record and the exact source it ran
(`source_snapshot/`); files equal to another stored file are listed in the repository's `COPIES.tsv`. Saved run
records keep their original run IDs and paths, so a saved path or checkpoint name is a historical identifier, not a
file that must exist here.

The pose actor has no stage here: it is an export of the it11 model 600 checkpoint
(`../submission/experts/pose/`). The sprint net now in `final.pt` was trained in `../../gallop_sprint/`, the robust net in `../../gallop_robust/`.
