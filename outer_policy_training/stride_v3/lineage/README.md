# Lineage

The training stages behind the Stride networks that `submission/final.pt` still uses: the robust actor
(`policy/nets/stride_robust.pt`) and the grip classifiers (`policy/nets/stride_grip_*.pt`).

1. **Prior control** (`stride_control_v2/prior_control/`): from the it21 model 1400 and it11 model 600 checkpoints,
   a mixed-command stage (model 199) and a control stage (model 399).
2. **Control warm start** (`stride_control_v2/control_warm/`): the model 399 export that starts terrain training.
3. **Terrain** (`stride_control_v2/terrain_smoke/` model 39, its export `terrain_smoke_export/`, then
   `terrain_training/` model 100): the robust actor.
4. **Grip classifiers** (`stride_control_v2/grip_classifiers/`): three traction classifiers trained on histories
   collected with `data_generator_policy/`.

Each stage folder has its saved settings (`params/`), experiment record and the exact source it ran
(`source_snapshot/`); files equal to another stored file are listed in the repository's `COPIES.tsv`. Saved run
records keep their original run IDs and paths.

The pose actor has no stage here: it is an export of the it11 model 600 checkpoint
(`../submission/experts/pose/`). The sprint net now in `final.pt` was trained in `../../gallop_sprint/`.
