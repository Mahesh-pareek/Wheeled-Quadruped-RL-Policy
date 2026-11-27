# stride_v3_training: the code that trained Stride v3 (the fast net)

Stride v3 = five PPO actors (nominal/control, pose, robust, sprint, recovery) plus 3 sprint-confidence and 3 grip
classifiers with arbitration, exported as one TorchScript mixture. The exact policy used here is
`router_v2/inputs/stride_v3/policy.pt` (md5 913ed761, identical to `submission/final.pt` on the `stride-control/version-3_2026-11-11_02-04-57` branch).

**This folder is an overlay, not a standalone repo.** It holds only the files that Stride's training tree adds to,
or changes in, this repository's starter code (`main`); files identical to `main` are not repeated. Stride's tree
uses its own versions of a few shared files (`scripts/mjlab/train.py`, `scripts/_actuator.py`, `scripts/_analytics.py`,
`scripts/_scene_builder.py`, `scripts/_scene_load.py`, `scripts/sim2sim_mujoco_dhav1w.py`,
`xterra_loco/deploy/mjlab_writer.py`, `backtester/`), so lay it over a separate checkout of `main`, not over this branch:
```
bash ../scripts/restore_copies.sh outer_router/stride_v3_training/   # copies stored once (repo root COPIES.tsv)
git worktree add ../stride main && cp -r stride_v3_training/. ../stride/ && cd ../stride
```

| path | what |
|---|---|
| `iterations/stride_control/` | the Stride task, policy modules (traction classifier, sprint adapter, heading actor), benchmarks and results |
| `scripts/stride_control/` | training (`train.py`, `stage.py`, `continue_stage.py`), exports (`export*.py`, `export_mixture.py`), campaigns, verification (`verify_package.py`, `verify_lineage.py`, `verify_v3.py`) |
| `tests/stride_control/` | unit tests |
| `lineage/stride_control_v2/`, `lineage/stride_control_v3/` | per-stage configs, parameters and source snapshots of every training stage: `<stage>/source_snapshot/` is the exact task code that stage trained with |
| `submission/` | Stride's MODEL_CARD.md (training and ancestry, reproduce commands), manifest, expert configs (`experts/*/`), verification records |
| `docs/` | scorecard, velocity-metric and backtester specs |

Not repeated here (already on the `stride-control/version-3_2026-11-11_02-04-57` branch at the same paths): the 42 stage checkpoints under `lineage/` (`model_*.pt`,
`final*.pt`, `gate.pt`), the classifier datasets (`lineage/stride_control_v2/gate/dataset.npz`,
`lineage/stride_control_v3/classifier/dataset.npz`), and `submission/final.pt` / `final_weights.pt`.
The README snapshots inside six v2 `source_snapshot/` folders had job-submission instructions removed.
Reproduce: follow `submission/MODEL_CARD.md` ("Training and ancestry").
