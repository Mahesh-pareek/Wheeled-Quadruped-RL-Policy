# Lineage: IDH drivers behind IDH_newgate_v2

The training records for the four drivers in `kit_tests/policies/IDH_newgate_v2/`.
They come from one run of `scripts/stride_rmaid/chain.py --variant IDH` (15 Nov 2026), which replays PR #14's whole
driver chain with the Intrinsic Dynamics Head switched on (see `iterations/stride_rmaid/README.md`).

| File | What it is |
|---|---|
| `state.json` | The chain's own record: for every step, the run, the checkpoint picked, every candidate's triage score, the `STRIDE_*` / `XT_*` settings and the time taken |
| `chain.log` | The chain's step-by-step log |
| `stages/<step>/` | For each PPO step: the checkpoint the chain handed on (`model_<n>.pt`), `params/` (`agent.yaml`, `deploy.yaml`, `env.yaml`), `experiment.json` (warm start, source snapshot, settings) and `rmaid_variant.json` (IDH settings) |
| `stages/<step>_triage.log`, `stages/SA_search.log` | The triage race (or adapter search) that picked the hand-over checkpoint |
| `gatefix/` | Inputs and results of the gate retrain: PR #14's 16 traction training tracks, its 14 holdout tracks, and the holdout safety summary for round 2 |

The other files the policy depends on are elsewhere in the repo:

* Driver packages actually composed: `kit_tests/policies/IDH_newgate_v2/slots/F_{control,robust,sprint,recovery}/`
* Retrained gate classifiers and the exact dataset they were trained on: `kit_tests/policies/gates/IDH_v2/{gate.pt,training.json,dataset.npz}`
* PR #14's original classifier dataset (the gate fix's starting point): `lineage/stride_control_v3/classifier/dataset.npz`
* PR #14's package, the base of every composition: `submission/`; PR #14's own lineage: `lineage/stride_control_v{2,3}/`

## Chain as it ran

The calibrated dynamics-reward weight `w` is from each step's training log (`w` is set after 10 head warm-up
iterations so the penalty is 5 % of the mean |reward| per step).

| Step | Driver | Handed on | Physics dt / decimation | IDH `w` |
|---|---|---|---|---|
| C1 | control | model_199 | 5 ms / 4 | -8.67 |
| C2 | control | model_399 | 5 ms / 4 | -28.78 |
| C3 | **control** | model_initial (C2's model in C3's 2.5 ms setup) | 2.5 ms / 8 | -45.81 |
| S1 | sprint | model_0 | 5 ms / 4 | -15.87 |
| R1 | robust | model_39 | 2.5 ms / 8 | -26.8 |
| R2 | **robust** | model_0 | 2.5 ms / 8 | -42.86 |
| SA | sprint | adapter search, then fold (no PPO) | - | - |
| S4 | sprint | model_initial | 2.5 ms / 8 | -46.09 |
| S5 | sprint | model_450 | 2.5 ms / 8 | -71.56 |
| S6 | sprint | model_initial | 2.5 ms / 8 | -446.5 |
| S7 | sprint | model_599 | 2.5 ms / 8 | -446 |
| S8 | sprint | model_initial | 2.5 ms / 8 | -1276 |
| S9 | **sprint** | model_599 | 2.5 ms / 8 | -1272 |
| V1 | recovery | model_0 | 5 ms / 4 | -11.12 |
| V2 | **recovery** | model_100 | 5 ms / 4 | -11.98 |

Bold steps give the four composed drivers. No step needed the fallback (PR #14's hand-over checkpoint).
`model_initial` and `model_0` picks mean the triage scored the warm start (or its first update) best, so that
stage changed the driver little or not at all. C0 / S0 / S2 are exports or folds of PR #14's own checkpoints,
which are in `lineage/stride_control_v{2,3}/`.

TensorBoard events, the other checkpoints of each step and the full training logs are not included (about 140 MB per
step); they stay in the cluster run folder.
