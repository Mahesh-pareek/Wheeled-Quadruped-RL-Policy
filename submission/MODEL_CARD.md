# IDH_newgate_v2: Stride Control v3 with Intrinsic Dynamics Head drivers and a retrained traction gate

This is PR #14's Stride Control v3 controller with its four PPO drivers (control, robust, sprint, recovery)
re-trained with an **Intrinsic Dynamics Head (IDH)**, and its traction-gate classifiers re-trained on those
drivers' own gait. The pose driver, sprint adapter, grip classifiers, gate settings and inference contract are
PR #14's, unchanged. Local simulation results only; no hardware test and no official leaderboard result.

PR #14's package, which every composition starts from, is now in `lineage/stride_control_v3/submission/`; the
scripts point there.

## Algorithm

### Drivers: PPO with an Intrinsic Dynamics Head

Paper: Arora & Ratha 2026, *Dynamics Aware Quadrupedal Locomotion via Intrinsic Dynamics Head*, arXiv 2605.01227.
Code: `iterations/stride_rmaid/` (`model.py`, `regularizer.py`, `runner.py`), switched on with `XT_VARIANT=IDH`.

* **Head.** A linear layer 128 -> 16 on the actor's last hidden layer (actor: 372 -> 512 -> 256 -> 128 -> 16, ELU,
  as PR #14). It is zero-initialised and used only in training; it is not part of the deployed policy.
* **Target.** The applied joint torques for the 12 leg joints and 4 wheels, averaged over the control step's physics
  substeps and divided by each joint's effort limit (hip/thigh 40, calf 80, wheel 14 N m).
* **Auxiliary loss.** `L_dyn = alpha * sum_j (tau_pred_j - tau_j)^2` is added to the PPO loss (alpha 3e-3, 0.1 during
  the head warm-up). It also trains the shared actor trunk.
* **Dynamics reward.** `r_dyn = w * mean_j (tau_j - tau_pred_j)^2 * dt` is added to PR #14's reward. It penalises
  gaits whose torques the head cannot predict. Each stage runs 10 warm-up iterations with `w = 0`, then fixes `w` so
  the penalty is 5 % of the mean |reward| per step. The calibrated `w` ranged from -8.67 (C1) to -1272 (S9); every
  stage's value is in `lineage/stride_rmaid_IDH/README.md`.
* Everything else in every stage is PR #14's: rewards (directional progress, velocity/yaw tracking, heading,
  orientation, launch progress, stance, joint/action regularisation, joint limits, velocity margin, contact
  penalties, same-side wheel clearance), PPO settings, actor-prior and symmetry regularisation, terrains, payloads,
  domain randomisation and command ranges. Each stage ran with its own saved PR #14 source snapshot and recorded
  `STRIDE_*` settings; the exact files are in `lineage/stride_rmaid_IDH/stages/<step>/params/`.

### Training chain

`scripts/stride_rmaid/chain.py --variant IDH` replays PR #14's whole chain from it21_a model 1400 (24 steps; full
table in `iterations/stride_rmaid/README.md`, run record in `lineage/stride_rmaid_IDH/`). After each PPO step every
saved checkpoint is exported and raced in PR #14's own triage, and the best passing one is handed on. The composed
drivers are:

| Driver | Final step | Checkpoint | `final.pt` sha256 (driver package) |
|---|---|---|---|
| control | C3 (control_surface240) | model_initial, i.e. C2 model_399 | `0dfd4c9a…667d8d` |
| robust | R2 (surface400) | model_0 | `d0cd61dc…bd5332` |
| sprint | S9 (focus_push10_600) | model_599 | `cea3b310…bdf7f0` |
| recovery | V2 (recovery_terrain_600) | model_100 | `5ff22be5…36b979` |

The driver packages are in `slots/F_<driver>/`. The sprint driver also carries the adapter found in step SA
(PR #14's adapter search, re-run on the IDH chain).

### Gate: PR #14's traction classifiers, re-trained on the IDH gait

With PR #14's classifiers, IDH's sprint driver never steered: the classifiers had only seen PR #14's own drivers and
never reached their 0.9 confidence threshold, so the sprint driver drove 0 % of an 8 m/s dash (PR #14: 97 %).
`kit_tests/gate_fix.py` fixes this with PR #14's own scripts, which exist to add new-gait trajectories:

1. Drive the IDH policy, and a copy with the gate held open, over PR #14's 16 traction training tracks
   (friction 0.04-1.0, 0 / 5 kg) at 7.5, 8.0, 8.5 and 9.0 m/s, with team physics (5 ms, 1 % motor noise).
2. Add those drives to PR #14's classifier dataset (`lineage/stride_control_v3/classifier/dataset.npz`) with
   `augment_traction.py`.
3. Train a new 3-model ensemble with `train_traction.py` (228/64/32/1 ELU, 160 epochs, seeds 7611 / 7613 / 7619):
   54,515 training and 18,070 held-out samples, held-out accuracy 0.937 / 0.942 / 0.939.
4. Replace only the sprint-confidence classifiers. Grip classifiers and every gate setting stay as PR #14's
   (threshold 0.9, low-grip cap 5.5 m/s, sprint tilt guard 0.4 rad, recovery above 7 m/s capped at 3 m/s).

The classifiers, their training record and the exact training dataset are in `kit_tests/policies/gates/IDH_v2/`.

## Policy and inference contract

Same as PR #14: 360 inputs (six frames x 60 values, term-major, oldest first), 16 outputs (12 leg-position targets
and 4 wheel-velocity targets) at 50 Hz, one robot per instance, `reset()` at every episode start. The IDH head is not
exported, so the deployed actors have exactly PR #14's shapes. `agent.yaml` is PR #14's composition descriptor and
`deploy.yaml` is the one `scripts/stride_rmaid/compose.py` writes; robot limits and actuator settings are unchanged.

## Results (evaluation only, 16 Nov 2026; `kit_tests/BENCHMARKS.md`)

Team dash, 27 runs (9 seeds x 7.5 / 8.0 / 8.5 m/s, 5 ms physics, 1 % motor noise):

| | IDH_newgate_v2 | IDH (PR #14 gate) | K (PR #14 chain re-run) | PR #14 |
|---|---|---|---|---|
| Passed | 27/27 | 27/27 | 27/27 | 27/27 |
| 100 m at 7.5 m/s | 15.00 s | 15.32 | 15.28 | **14.81** |
| 100 m at 8.0 m/s | **14.13 s** | 15.30 | 15.23 | 14.16 |
| 100 m at 8.5 m/s | 17.04 s | 15.25 | 15.25 | **14.35** |
| Mean 100 m | 15.39 s | 15.29 | 15.25 | **14.44** |
| Wheel clearance, worst run | **18.3 cm** | 17.3 | 16.7 | 16.3 |
| Body tilt, worst run | 26.5° | **12.5°** | 14.2° | 23.9° |

* **Terrain suite (27 cases):** 26 passed (same as PR #14). Worst pitch 0.158 rad (PR #14: 0.383), speed error
  0.116 m/s rms (0.146), energy 617 J (684). These cases run below 7 m/s, where the gate never uses the sprint driver.
* **Surface suite (14 cases):** 7 passed (PR #14: 5).
* **Traction safety (14 holdout tracks, friction 0.06-0.9, 0 / 5 kg, 8 m/s):** 14/14, no falls or collisions. On
  slippery tracks it covers 54-92 m, like PR #14, so the new gate still holds the sprint driver back on low grip.

## Known limitations

* **8.5 m/s.** IDH's sprint driver tilts up to about 27°, trips the gate's wobble guard, and the recovery driver
  drives for 3 s at 3 m/s, costing about 3 s. At this command the policy is slower than PR #14. The planned fix
  (re-train the sprint stages with a tilt penalty) has not been done.
* **One seed.** Each chain step ran once; run-to-run noise between training seeds was not measured.
* Several chain steps handed on their warm start or first update (`model_initial` / `model_0`, see the table in
  `lineage/stride_rmaid_IDH/README.md`), so not every PR #14 stage changed the IDH drivers.
* The chain's own final evaluation step (E) logged failures for the terrain and surface suite jobs; those suites were
  re-run separately (`scripts/stride_rmaid/diagnose.py`) and give the numbers above.
* Not run on this policy: the teammate kits (grass dash, gauntlet, envsuite) and the ladders.
* No hardware test, unmodified official evaluation or leaderboard ranking is claimed.

## Files and checksums

| File | sha256 |
|---|---|
| `final.pt` | `5941d3a87ee8813466ea89ec2735c7b1ce260adad096be41d57eea20a2eb7da6` |
| `final_weights.pt` | `5d5f163b4ab44c479ceac84152e95a78d072204b4a35c76924de2c7e3843b6ae` |
| `kit_tests/policies/gates/IDH_v2/gate.pt` | `9b38bd7550f4cf328714dab2497ca9011aaeb5cec180c0ffe5928c2c4af6534b` |
| `kit_tests/policies/gates/IDH_v2/dataset.npz` | `b81117cdb4b2a225e4240e6dc7019320c965aa6cc22ebbc4bac2df1cc1a59175` |
| `lineage/stride_control_v3/classifier/dataset.npz` (PR #14) | `927af58feadcf9902523c4d691d4538098b42c5a91782750cc03f5d994d9ec11` |

`manifest.json` records the IDH composition before the gate was swapped (policy `cb89092a…`); `PATCHED` records the
swap. `final_weights.pt`'s classifier tensors are identical to `gate.pt`, and all four drivers' source hashes match the
driver packages in `slots/`.

## Reproduce

```bash
python scripts/export_final.py --check submission/final.pt
PYTHONPATH=.:scripts/stride_control python -m pytest iterations/stride_rmaid/tests -q
python scripts/stride_rmaid/check_parity.py                      # PR #14 rebuilds exactly with this code
python scripts/stride_rmaid/chain.py --variant IDH               # driver chain (GPU)
python kit_tests/gate_fix.py --variants IDH --tag _v2 --record-cmds 7.5 8.0 8.5 9.0 \
       --stages open record train build team safety              # gate retrain + team dashes + safety
```

On the cluster use `scripts/stride_rmaid/launch.sh` and the PBS files in `kit_tests/` (`RUN_ON_CLUSTER.md`,
`kit_tests/README.md`). PPO re-training is stochastic and is not promised to reproduce identical weights.
