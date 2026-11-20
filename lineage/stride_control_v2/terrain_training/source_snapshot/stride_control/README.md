# Stride control campaign

This campaign compares flying-trot v3 and it11, checks later team checkpoints, and develops a controller with separate fast-running, low-speed, and body-pose experts. Selection uses measured motion, payload control, command tracking, and failure counts. The most recently trained checkpoint is not automatically the selected one.

The working branch is `stride-control/version-1`, based on main commit `50361b7e582794a96690eadbb44f209377280b51`. Candidate packages and raw training output are preserved under `analysis/stride_control/`. The selected policy is now in `submission/`; its exact tested TorchScript hash, architecture, lineage and limitations are in [the model card](../../submission/MODEL_CARD.md).

## What has been measured

All comparisons below use the same updated central robot model, MuJoCo 3.10.0, physical actuator limits, wheel contact friction, and evaluation code. The XML and URDF hashes are recorded in `benchmarks/robot_provenance.json`. These assets match flying-trot v3 and the shared central read-only assets; main retained older wheel inertia and older URDF masses. No motor-limit, mass, inertia, or PD-gain optimization was performed.

The full repository battery at one shared command of 5.5 m/s gives:

| Policy | Team proxy / 100 | Nominal 100 m, with driver | Tracking component | Falls |
| --- | ---: | ---: | ---: | ---: |
| v3 reference | 88.38 | 17.976 s | 0.745 | 0 |
| it11 reference | 91.82 | 18.369 s | 0.743 | 0 |
| it18f reference | 91.61 | 17.603 s | 0.766 | 0 |
| it21, gain 12, 20 s memory | 91.67 | 17.370 s | 0.791 | 0 |
| it21, scheduled gains 6 / 24 | 91.70 | 17.414 s | 0.791 | 0 |
| First combined fast / low-speed policy | 92.20 | 17.386 s | 0.859 | 0 |
| **Selected three-expert policy with corrected yaw feedback** | **93.10** | **17.191 s** | **0.983** | **0** |

Raw per-case results, including excluded stress cases and commands outside individual declared envelopes, are in `benchmarks/full_common55/` and `benchmarks/dual_full55/`. This is the team's technical proxy, not the organizer's hidden score. Its speed component saturates at 4 m/s average; retain raw speed, time, drift, and both absolute and signed mechanical COT when comparing fast policies. The driver supplies corrective yaw in the full dash battery. Those runs do not measure unassisted lane keeping.

Separate unsteered, immediate-start runs show:

- The scheduled-gain fast controller reaches a 7.039 m/s highest one-second mean and finishes 100 m in 16.103 s at command 7.0. Its first combined version preserves these values.
- A 600-update sprint specialist reaches 7.227 m/s and 15.707 s at command 8.0, but exits even the 20 m diagnostic lane with a 5 kg front-offset payload at command 5.5. This checkpoint is not an overall winner without a validated control correction.
- A gravity-based yaw-rate feedback variant retains approximately 7.035 m/s and 16.103 s at command 7.0. At command 5.5, front-offset payload terminal drift changes from 4.726 m to 0.038 m; opposite-offset drift changes from -7.521 m to -3.140 m. It has zero falls in its 27-case robustness screen. The partial 0.5 blend variant has a fall and is excluded.

A peak is a measured one-second mean of world-forward velocity, not the requested speed or a one-step spike. Earlier published v3's 6.60 m/s used a different launch protocol. The shared-command and shared-model reruns are the basis for direct comparisons here.

## Why separate experts

The first 200-update continuation from the it21-derived source improved in-place-turn tracking from approximately 0.63 to 0.93 and 1 m/s tracking from 0.95 to 0.99. It also reduced peak speed and increased offset-payload drift. The v3-restoration continuation did not produce a better overall result. Keeping a frozen fast expert avoids throwing away the speed gain while improving slow control.

A subsequent control-focused run used 35% mixed low-speed commands, 30% lateral commands, 15% in-place turning, 15% standing, and 5% faster transition commands. The final checkpoint has a mean tracking score of 0.9807 across 19 control cases and no falls across those cases plus a stop/reverse transition. Its lateral scores are approximately 0.992 and its in-place-turn scores approximately 0.980. Intermediate checkpoints at updates 100, 150, and 200 exhibit self-contact failures during turning and must not be promoted.

The first combined policy passed 39 transition/robustness cases and 23 additional pose/noise/initial-state cases without falls. All five perturbed-start 100 m runs and five noisy, delayed-control runs finished. V3 exited the 5 m lane in three of the five perturbed-start runs; it11 finished all five. The combined policy took 21.61–21.80 s in the noisy/delayed cases, versus 24.06–24.18 s for it11. These are finite simulation checks, not an estimated real-world failure probability.

The initial combined policy's body-pose tracking was weaker than it11's. A separate it11 expert therefore handles crouch, pitch, and roll requests, with continuous blending. Positive height requests retain the nominal controller. This pose combination passed 32 pose and transition cases without falls. Crouching and pitching at full running speed still track poorly even when the robot stays upright; do not equate survival with pose accuracy.

## Implementation

`policy.py` contains the inference components:

1. Six frames of the existing 60-value observation, in term-major oldest-first order, form the 360-value external input.
2. Heading filters reconstruct twelve history values for the 372-input actors. The filters use chronological 50 Hz calls and must be reset at episode boundaries.
3. The actor is averaged with its left/right reflection. Joint permutation, hip signs, axial gyro signs, gravity, commands, and pose signs are transformed consistently.
4. Straight/turn feedback gains are scheduled continuously. Gains already folded into saved first-layer weights are never applied twice during reconstruction.
5. A smooth command-speed gate blends the fast and low-speed experts. Every expert advances its own filter on every call, including while its output weight is zero.
6. A smooth pose-command gate optionally selects it11 for crouch, pitch, and roll. Nonzero pose requests have an explicit, more restricted speed envelope in `deploy.yaml`.

The yaw-rate variant estimates Euler yaw rate from body gyro and projected gravity. For ZYX attitude it uses `-(wy * gy + wz * gz) / (gy² + gz²)`, with a denominator floor near the pitch singularity. It applies this correction near straight commands and returns to body-z rate for commanded turns. A finite-difference rotation test verifies the expression. The change uses existing observations; it does not read simulation yaw or payload mass.

The alternative v3 experiment restores its missing heading columns from its own ancestor without changing the retained columns. Zero heading input exactly preserves the original speed actor. That candidate remains an experiment because stronger later sources performed better.

`observations.py` uses one shared noisy gyro sample for the actor and its training heading features, updates once per simulation control step, and resets only affected environments. `regularizer.py` adds a frozen warm-start teacher penalty and reflection-consistency loss to PPO. Teachers are saved with checkpoints.

Training includes payload inertia changes, sliding and rolling-friction variation, pushes, joint position and motor-speed-margin penalties, self-contact termination, and a 60-degree tilt bound. The corrected self-contact sensor filters robot contacts and excludes the ground. An early smoke run with an incorrect contact filter is invalid and is excluded from reported learning results.

Training uses 5 ms implicit integration for throughput. Evaluation uses the updated XML's 0.5 ms RK4 integration. All promotion decisions therefore require evaluation outside the training simulator.

## Reproduction and deployment

Use `scripts/stride_control/train.py` with task `xTerra-StrideControl-Dhav1w-v1` and an explicit 372-input actor / 416-input critic warm start. `stage.pbs` accepts the stage name, source checkpoint, training profile, speed ceiling, heading time constant, environment count, and iteration count through the documented `STRIDE_*` variables. Each run saves its exact learner parameters, source snapshot, source hashes, warm-start hash, and experiment settings.

`scripts/stride_control/export_mixture.py` builds the inference package from immutable expert exports and checks each reconstruction against the original TorchScript expert. Composite `final_weights.pt` is a named expert bundle, not a single PPO checkpoint. It can be rebuilt with `build_bundle`; continue training an individual expert's checkpoint rather than loading the composite into PPO.

The composite `agent.yaml` describes the actual composite architecture. Original expert learner configurations remain unchanged in `experts/*/agent.yaml`, alongside their deployment descriptors and checkpoints. The top-level deployment descriptor describes the derived external interface and conditional expert selection. It is not represented as an unchanged descriptor from one learner run.

Run `python scripts/stride_control/verify_package.py <package>` to check package hashes, reconstruction parity across 1,024 sequential inputs, reset cycles, finite output, and local inference timing. Local timing is not an onboard hardware measurement. The policy accepts one `(1, 360)` observation and returns one `(1, 16)` action every 0.02 s. Call `reset()` before each episode. Full history backfill also resets the heading filters.

All cluster computation, including Python, evaluation, and packaging, belongs in the approved main queue with its required minimum GPU allocation. Submit from the isolated iteration root so `DHAV_REPO`, runtime state, logs, checkpoints, and reference copies remain inside that root. Use unique run and output names; exporters and evaluators refuse to overwrite existing packages/results. Do not run compute or Git on a login node, alter shared environments, or delete other work.

## Final selection

The selected configuration combines the stable corrected-yaw fast expert, control-stage model 399, and it11 pose expert. It passed all 156 final validation runs with no falls or dash DNFs, including 40 stochastic cases using fresh seeds. All ten perturbed offset-payload dashes finish within the 5 m lane. The faster sprint specialist remains rejected because its offset-payload drift and rough-terrain failures persist. Mean absolute mechanical COT remains higher than it11, and fast-running pose tracking is weak. The final model card preserves these limits and the exact tested artifact hashes.
