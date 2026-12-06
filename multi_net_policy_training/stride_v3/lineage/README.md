# Stride v3 lineage

The training stages behind Stride v3's robust actor and its grip classifiers. The robust actor (stage 07) is not in
`submission/final.pt`: the robust net there was trained in `../../gallop_robust/`. The grip classifiers are in
`final.pt` (`final_policy/nets/stride_grip_{0,1,2}.pt`). No checkpoints are stored; their sha256 are below.

```
it21 model 1400 (slow-net chain) ──export, gain 12──> 01 ──> 02 mixed commands (ckpt 199) ──export──> 03
   ──> 04 control (ckpt 399) ──export──> 05 ──> 06 terrain smoke (ckpt 39) ──export──> 06/export
   ──> 07 terrain training (ckpt 100) = Stride v3's robust actor
grip_classifiers/: three traction classifiers, trained on histories collected with grip_classifiers/data_generator_policy/
```

| folder | what it holds |
|---|---|
| `01_warm_start_it21_gain12/` | the gain-12 export of it21 model 1400 that starts stage 02: `deploy.yaml`, `agent.yaml`, `manifest.json` |
| `02_mixed_commands_ckpt199/` | mixed-command training from 01; checkpoint 199 picked |
| `03_export_ckpt199/` | the export of 02's checkpoint 199 that starts stage 04 |
| `04_control_ckpt399/` | control-focused training (profile `control`, speed cap 7.0, anchor 0.05) from 03; checkpoint 399 picked |
| `05_export_ckpt399/` | the export of 04's checkpoint 399 that starts terrain training |
| `06_terrain_smoke_ckpt39/` | terrain training (mixed surfaces, 2.5 ms physics, 8-step action delay, speed cap 8.5) from 05; checkpoint 39; `export/` is the warm-start file stage 07 loaded |
| `07_terrain_training_ckpt100/` | the 400-update terrain stage from 06's export; checkpoint 100 picked: Stride v3's robust actor |
| `grip_classifiers/` | the three traction classifiers: settings and results (`training.json`), the 12,764 sampled histories' sources, and the retraining check (`rebuild_verification.json`); `data_generator_policy/` is the earlier candidate that collected the data (not deployed) |

Each training stage has its saved settings (`params/`), its experiment record (`experiment.json`: warm start and its
sha256, knobs, sha256 of every source file) and the source it ran (`source_snapshot/stride_control/`). Each export folder
has `deploy.yaml`, `agent.yaml` and `manifest.json`. Files equal to, or a few lines from, another stored file are kept once
and listed in the repo root's `COPIES.tsv` / `NEAR_COPIES.tsv`; `bash scripts/restore_copies.sh
multi_net_policy_training/stride_v3/lineage/` puts them back. Paths inside the saved records (`analysis/stride_control/…`)
are the original run's and are kept as identifiers.

The settings of the two starting checkpoints, it21 model 1400 and it11 model 600 (the pose actor's source), are
slow-net chain runs; see `../../slow_net/03_wheels_heading_sprint_chain/`.

## Checkpoints (not stored)

| checkpoint | sha256 |
|---|---|
| it21 model 1400 (start) | `84f9efb1e0474917306af192b9b5db272bf9de122ba66b3af7b30febcc4c4416` |
| it11 model 600 (pose actor) | `6f43df6c551e38e5f3c154cccf7791088462e3cedf370a40ed544166f97e2ba0` |
| 01 export (`final_weights.pt`) | `f8859ac6982bba01c6b0084b599b291db160d62843373837ce09327b56a76482` |
| 02 model 199 | `5bd5d53f239e3e8139e82c93b841ed670b835d90bb0e277dde6b209772625f14` |
| 03 export (`final_weights.pt`) | `5de729bf44cd5a2739a0590782e837b70863631dc9ef06346d1e43b60f5a5fd8` |
| 04 model 399 | `da48eba654c8288a341faf80bfdbb229e30db9a6762145c609f7caa6d94f3e45` |
| 06 export (`final_weights.pt`, stage 07's warm start) | `7dda6d48a616e0bde3629f5b1c5e790382025873d45d02913c679db670d2cdb7` |

The stages 01-04 ran from base commit `50361b7e582794a96690eadbb44f209377280b51` of Stride's original repository; the
policy selected from them has sha256 `5d74e5cd166c1264519387cb9c4e63f3303badacb997c829c98e0617a9407411`.
