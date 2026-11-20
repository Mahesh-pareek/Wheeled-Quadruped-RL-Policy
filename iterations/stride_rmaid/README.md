# PR #14 + RMA / Intrinsic Dynamics Head

Four variants of PR #14's Stride Control v3, each produced by replaying PR #14's
**whole training chain** (from it21_a model 1400) with one idea switched on:

| Variant | What changes in every driver (control, robust, sprint, recovery) | Compare with |
|---|---|---|
| `K` | nothing: PR #14's own code path, re-run (the control) | shipped PR #14 |
| `RMA` | + Rapid Motor Adaptation (Kumar et al. 2021, arXiv 2107.04034) | K |
| `IDH` | + Intrinsic Dynamics Head and dynamics reward (Arora & Ratha 2026, arXiv 2605.01227) | K |
| `BOTH` | + both | K, RMA, IDH |

The pose driver (it11 model 600) is kept as shipped in all four. Sprint adapter,
gate settings and both classifier ensembles are PR #14's, unchanged, so the only
difference between variants is how the drivers were trained.

## The chain (scripts/stride_rmaid/chain.json)

| Step | PR #14 stage | Driver | Iterations / envs | Source snapshot | Hand-over test |
|---|---|---|---|---|---|
| C0 | it21_g12_tau4 export | control | - | current | - |
| C1 | it21_anchor_a | control | 200 / 2048 | it21_anchor_a | triage 5.5-7.0 |
| C2 | control_a | control | 400 / 2048 | control_a | control battery |
| C3 | control_surface240 | **control** | 240 / 512 | control_training | control battery |
| S0 | it21 scheduled export (gain 6, turn 24) | sprint | - | current | - |
| S1 | v2 sprint 600 | sprint | 600 / 2048 | sprint_training | triage 5.5-8.0 |
| S2 | adapted25 fold (1.1/1.2/1.45) | robust | - | current | - |
| R1 | surface_smoke_b | robust | 40 / 512 | terrain_smoke | triage 5.5-8.5 |
| R2 | surface400 | **robust** | 400 / 512 | terrain_training | triage 5.5-8.5 |
| SA | adapter search on the v2 composition, then fold | sprint | 3 gen x 40 | current | search score |
| S4 | rigid_seed02_smoke40 | sprint | 40 / 512 | rigid_initial | speed gate |
| S5 | rigid_seed02_drive600 | sprint | 600 / 512 | drive599 | speed gate |
| S6 | focus_drive599_dt25_smoke40 | sprint | 40 / 1024 | focus_smoke | speed gate |
| S7 | focus_drive599_dt25_600 | sprint | 600 / 1024 | focus550 | speed gate |
| S8 | focus_push10_smoke40 | sprint | 40 / 1024 | push_initial | speed gate |
| S9 | focus_push10_600 | **sprint** | 600 / 1024 | selected_sprint | speed gate |
| V1 | recovery_terrain_smoke40 (from R2) | recovery | 40 / 512 | recovery_smoke | recovery triage |
| V2 | recovery_terrain_600 | **recovery** | 600 / 512 | selected_recovery | recovery triage |
| A_* | RMA phase 2 for each final driver (RMA, BOTH only) | all four | 300 | as the driver | - |
| F | composition into PR #14's bundle | | | | |
| E | PR #14's qualification: fine-step dashes, team dashes, terrain and surface suites | | | | |

Each stage runs with **its own saved source snapshot** and its recorded
`STRIDE_*` settings. After each stage every saved checkpoint is exported and
raced in PR #14's own triage; the best passing one is handed on (if none pass,
PR #14's hand-over checkpoint is used and flagged in `state.json`).

## RMA (iterations/stride_rmaid: facts.py, nets.py, model.py, runner.py, deploy.py)

* **Env facts e (20):** payload mass and COM shift, wheel sliding and rolling
  friction, wheel contact softness (sand), ground height under each wheel.
  Only what PR #14 already randomises. Action delay is left out: PR #14
  resamples it every step, so it is not a lasting property of the world.
* **Encoder mu:** 20 -> 256 -> 128 -> z (8). **Driver:** [372 inputs, z] -> 512 -> 256 -> 128 -> 16.
  The z columns start at zero, so each stage starts exactly at its warm-start driver.
* **Adaptation module phi:** last 25 frames (0.5 s at 50 Hz, the paper's 0.5 s)
  x 60 -> per-frame MLP 60 -> 32 -> 32 -> three 1-D convs -> z_hat (8).
* **Phase 1 (each stage):** PPO with z = mu(e); phi is regressed onto mu(e)
  alongside, so every checkpoint is deployable and can be raced in the triage.
* **Phase 2 (A_* steps):** the paper's adaptation step. Actor and mu frozen, the
  robot drives with z_hat = phi(history) (on-policy, DAgger-style), phi trains by MSE.
* **Deployed:** the driver keeps its own 25-frame history (PR #14's policy only
  receives 6 frames), mirror-averaged like PR #14 with phi applied to the
  mirrored history. mu is not deployed.

## Intrinsic Dynamics Head (model.py, regularizer.py, runner.py)

* **Head:** Linear 128 -> 16 on the driver's last hidden layer (same as the
  paper's extra outputs on the output layer), zero-initialised, training only.
* **Target:** applied joint torques, averaged over the control step's physics
  substeps, divided by each joint's effort limit (hip/thigh 40, calf 80, wheel 14 N m).
* **L_dyn** = alpha * sum_j (tau_pred - tau)^2 in the PPO loss (alpha 3e-3; 0.1
  while warming up). It trains the shared trunk too, as in the paper.
* **Dynamics reward** r = w * mean_j (tau - tau_pred)^2 * dt. PR #14's stages have
  reward scales from 0.75 to 10 progress weight, so w is set per stage: 10
  iterations of head warm-up with w = 0, then w is fixed so the penalty is 5 % of
  the mean |reward| per step (XT_IDH_RHO). The paper tunes w the same way by hand.

## Changes to PR #14's own files (all marked `# rmaid`)

* `iterations/stride_control/policy.py`, `scripts/stride_control/fold_adapter.py`:
  accept actors with z columns after the 372 PR #14 inputs; the fold also scales phi's input.
* `scripts/stride_control/export.py`, `scripts/stride_control/export_mixture.py`:
  build RMA drivers when a checkpoint has phi weights. Everything else unchanged;
  K and IDH checkpoints export exactly as PR #14's.

## Run

```bash
PYTHONPATH=.:scripts/stride_control python -m pytest iterations/stride_rmaid/tests -q
python scripts/stride_rmaid/chain.py --variant BOTH --smoke --device cpu      # whole chain, 2 rounds/stage
python scripts/stride_rmaid/chain.py --variant RMA                            # full run on a GPU
python scripts/stride_rmaid/chain.py --variant RMA --status
```

On the cluster: `bash scripts/stride_rmaid/launch.sh smoke` then
`bash scripts/stride_rmaid/launch.sh run` (see RUN_ON_CLUSTER.md).
Results: `analysis/rmaid/<variant>/` (state.json, chain.log, final/, evaluation/).

## Knobs

`XT_RMA_Z` (8), `XT_RMA_HIST` (25), `XT_RMA_ADAPT_COEF` (1.0), `XT_RMA_ADAPT_LR`
(5e-4), `XT_IDH_ALPHA` (3e-3; 0 = the paper's "w/o aux"), `XT_IDH_WARM_ALPHA`
(0.1), `XT_IDH_RHO` (0.05), `XT_IDH_CALIB_ITERS` (10), `XT_IDH_W` (fix w directly).
