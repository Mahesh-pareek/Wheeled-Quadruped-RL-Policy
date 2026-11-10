# Stride control v2 — candidate for review

The selected policy reaches **7.6353 m/s sustained world-forward speed** on nominal ground and uses terrain-trained experts and a sensor-based switching rule for low traction. This package is prepared for review. It has not been submitted to the competition or validated on hardware.

## Speed, control, and comparison

The immediate-start, unsteered nominal test requests 8 m/s, uses the unchanged reference robot and actuator contract, MuJoCo 3.10.0, RK4 integration at 0.5 ms, and 50 Hz policy calls. “Sustained” below means the last four seconds of the completed 100 m run.

| Measurement | Selected v2 |
| --- | ---: |
| Sustained world-forward speed | 7.6353 m/s |
| Sustained body-forward speed | 7.6175 m/s |
| Highest one-second mean world-forward speed | 7.6452 m/s |
| 100 m time | 14.7333 s |
| Average over the complete 100 m, including acceleration | 6.7873 m/s |
| Maximum lateral excursion in this run | 1.2492 m |
| Absolute mechanical cost of transport in this run | 0.9603 |

The 7.64 m/s sustained result must not be described as the average over the entire 100 m. The reported competition result of 6.87 m/s and informal reports around 7.4 m/s do not have a verified matching protocol here. This package therefore does not establish an official leaderboard win.

The robot XML and URDF are byte-identical to this repository's main branch at `e63c757b894755e9532cca499ea22a7912133fa2`, the shared central challenge assets, and flying-trot v3. No robot or actuator-limit change is included in this PR. All reported comparisons use these same assets; hashes are in [robot provenance](../iterations/stride_control/benchmarks/v2/robot_provenance.json).

The separate matched full battery uses command 5.5 m/s, the repository's lane-holding driver, and the same physical model. Its score is a transparent local technical proxy, not an organizer score. Historical measurements are retained with their original hashes in the comparison records.

| Policy | Local proxy / 100 | Nominal 100 m at command 5.5 | Tracking component |
| --- | ---: | ---: | ---: |
| Flying-trot v3 | 88.38 | 17.976 s | 0.745 |
| it11 | 91.82 | 18.369 s | 0.743 |
| Stride control v1 | 93.10 | 17.191 s | 0.983 |
| **Stride control v2** | **92.90** | **18.022 s** | **0.949** |

V2 improves the previous selected policy's separate fast-mode 100 m time from 16.1030 s to 14.7333 s, while adding explicit ice/sand training and broader collision testing. V1 retains a small advantage in the fixed-command proxy and some tracking measurements. V2 is not superior on every metric. At the shared command, mean absolute mechanical COT across dashes is 0.7805; it11's is 0.7442.

Representative control checks measure 1.0416 m/s for a 1 m/s forward command, 0.4804 m/s for a 0.5 m/s lateral command, and 0.9404 rad/s for a 1 rad/s in-place turn. Legs are active: steady leg-joint velocity RMS is 7.73 rad/s in the fast run. Legs account for 76.1% of absolute mechanical joint work in that run; this is not an electrical-energy measurement or a direct attribution of propulsion.

## Validation and limits

The validation collection contains **201 executed runs with zero detected falls or modeled self-collisions**:

| Battery | Runs | Result |
| --- | ---: | --- |
| Fine-step speed, fresh jitter/noise, delay, payload, transitions and 30 s endurance | 57 | Zero falls; all dash lane checks pass |
| New friction/payload combinations in the team backtester | 14 | All instrumented safety checks pass |
| Ice acceleration/command transitions | 3 | All instrumented safety checks pass |
| Full team terrain holdout | 27 | 27 safety passes; 26 mission successes |
| Fixed-command full battery, including operating probe and diagnostic stress cases | 32 | Zero falls; all scored dashes complete |
| Forward/lateral/yaw and loaded control | 20 | Zero falls |
| Pose commands and transitions | 32 | Zero falls |
| Extended ice/sand stress cases | 13 | 13 safety passes; 5 mission successes |
| Ice at command 5.5 m/s | 3 | 3 safety passes; zero mission successes |

These are executed cases, not 201 independent statistical trials. Some deterministic cases repeat across batteries. The team backtester uses 5 ms integration, impedance ratio 10, and its default 1% correlated motor disturbance, so its speed measurements must not be conflated with the fine-step nominal result. The exact evaluation helpers and backtester used for those records are included here because central main did not contain that harness. The separate fine-step scorecard uses its own unchanged 0.5 ms RK4 loop and does not add the backtester's motor disturbance.

A separate [matched 12 cm stair reproduction](../iterations/stride_control/benchmarks/v2/stairs12_matched/) uses the actual PR #12 `it21_b model_1600` artifact, the archived stair scene and the same current PR12/main robot, harness and nominal seed 42 for both policies. The reference's front-right and rear-right wheel geoms contact at **1.805 s**, matching the review's reported failure timing. Frozen v2 remains safe for **16 s**, but stalls at **1.02251 m** of command-aligned progress and fails the mission's progress and tracking criteria. This establishes a specific observed safety improvement, not successful stair climbing or general self-collision elimination. It is supplemental to the original 201 runs. Regenerated stair geometry has different contact properties and did not reproduce the reference collision; the exact scene, effective contact settings, hashes, raw metrics/events and commands are preserved with the comparison.

The full terrain suite uses the team's actual material definitions and different holdout geometry seeds. Sand is a compliant-contact and rounded-bump proxy: friction 0.52, solref 0.055/1, solimp 0.88/0.98/0.006, and 2.5 cm roughness. It does not simulate granular sinkage. The available team catalog contains no ice profile; ice tests use explicitly assumed low friction, with the tested holdout values and payloads preserved in each scenario record.

Important limitations:

- The 10 cm stairs mission remains incomplete: the robot stays safe but makes insufficient progress.
- Ice safety passes do **not** mean the robot follows an 8 m/s request on ice. It deliberately limits its internal speed request under uncertain traction. The high-speed ice missions fail the generic backtester's speed-tracking criteria despite passing safety checks.
- In the additional stress suite, all three long sand cases also miss the tracking tolerance, including command 5.5 m/s and the 5 kg loaded case. Ice at command 5.5 m/s averages 3.30, 4.68 and 5.49 m/s over the complete runs at friction 0.05, 0.10 and 0.18 respectively; all three miss the full mission criteria. Terrain tracking remains an improvement target.
- Pose safety is stronger than pose accuracy. Across the tested pose set, maximum mean height error is about 0.129 m and maximum pitch error about 0.133 rad; the largest errors occur during fast pose requests.
- The switching classifier is a heuristic, not a certified traction estimator. Its unfiltered calibration predictions contain false positives. Ensemble agreement, time persistence, body-state checks and conservative fallback are part of the deployed controller; only the reported closed-loop tests establish its observed behavior.
- The matched 12 cm stair case reproduces PR #12's reported collision timing under the preserved scene and current harness, but the full original evaluation environment has not been independently recovered. V2 avoids that contact in the tested run while failing to climb the stairs. Its preserved it21 ancestor remains model 1400; the comparison reference is PR #12's selected model 1600.
- No hardware tests, real ice/sand guarantees, or official leaderboard score are claimed.

Individual measurements, failures in rejected candidates, and source hashes remain available in the local campaign. The committed selected-policy records are in [validation records](../iterations/stride_control/benchmarks/v2/).

## Architecture and collision correction

The external contract remains one 360-value, term-major history input and 16 actions, called chronologically at 50 Hz with batch size one. Call `reset()` at each episode start. Full-history backfill also resets all expert and gate state.

Four frozen actors serve different conditions:

1. A newly terrain-trained control expert handles moderate speeds; its heading input receives an additional integral gain of 8.
2. The it11-derived pose expert handles crouch, pitch and roll requests, preserving its original gain-12 export behavior.
3. A terrain-trained fast expert handles high-speed operation while traction is uncertain.
4. The adapted sprint expert supplies the nominal fast gait, with thigh/calf/wheel output multipliers 1.1/1.2/1.45. Physical actuator limits are unchanged.

All actors advance their independent heading filters on every call. The control/terrain and sprint transitions use the 7–7.5 m/s command interval. Explicit pose requests fade the fast paths out over magnitude 0.03. The final weights descend from the it21 model 1400 fast source and it11 model 600 pose source plus new training; v3 is a comparison reference, not a component of this final bundle.

Three small classifiers use only the existing gyro, gravity, joint-position and joint-velocity histories. They use 228 inputs and 64/32-unit ELU hidden layers. Material labels are used during training, never provided at deployment. Sprint activation requires unanimous scores above 0.995 for 0.5 s, at least 1.5 s of warmup, and no active body-state guard. Scores are not calibrated probabilities. A filtered traction score limits the terrain expert's forward request to 5.5 m/s until confidence improves. Body-state inconsistency, tilt and angular-rate checks disable sprinting; stronger observation inconsistency routes recovery through the control expert. Recovery holds last three seconds.

The previous training contact pattern matched only each leg's hip and wheel. It missed **20 numbered thigh/calf collision shapes**. V2 changes it to include all **28 leg collision geoms**, checks contacts over every physics substep, removes the previous force grace threshold, and adds a self-contact penalty. Independent evaluation checks all modeled robot self-contact. Rejected fast candidates produced wheel-to-wheel, calf-to-trunk and thigh-to-trunk contacts; the selected candidate passed the recorded tests after these corrections and controller changes.

## Training and reproducibility

The preserved lineage contains the raw checkpoint, original learner parameters and exact training-source snapshot for each selected stage:

- The previous 600-update sprint run starts from the scheduled it21 export. The output adaptation is also folded into an exact warm-start actor for terrain training.
- A 40-update terrain smoke stage uses 512 environments; its model 39 initializes the next stage.
- A 400-update terrain stage uses 512 environments. **Model 100** is selected; later checkpoints lose nominal speed and are not selected merely for being newer.
- A separate 240-update control stage starts from the previous trained control actor; model 239 is selected.
- New terrain training uses 2.5 ms physics, eight substeps per policy call, randomized 0–20 ms action delay, 30% ice, 30% sand and 40% nominal contact samples, rough-ground geometry, pushes and 0–5 kg payload variation. PPO learning rate is 0.0001, teacher regularization 0.02 and symmetry regularization 0.1. Full values remain in the original `params/` and source snapshots.
- The classifier dataset contains 12,764 sampled observation histories, grouped by complete trajectories for calibration. Recorder histories are converted to the deployment layout using the actual deployment converter. Its three models retrain to tensor-identical weights from the preserved compressed dataset.

See [training lineage](../lineage/stride_control_v2/). `final_weights.pt` is a derived expert-and-gate bundle, not one raw PPO checkpoint. The top-level YAML files describe that composition; each actor's original training YAML files are preserved separately. The four final actors were compared tensor-for-tensor against their raw checkpoints and the stated gain/adaptation transformations.

The package rebuild produces exactly matching actions on 1,024 sequential inputs across 16 reset cycles. Optional TorchScript source-location records were removed and exact action parity was verified. Local one-thread inference measured 0.486 ms median and 0.694 ms p99; target onboard timing remains unmeasured.

All 30 policy unit tests pass, covering observation layout, heading state, reflection, expert mixing, gate reset, low-grip fallback and collision filtering. The standard `scripts/eval_hs_dhav1w.sh submission/final.pt` entry point also completes all 41 rollouts with zero reported falls. Its legacy survival/height check does not establish the strict self-contact criterion; those runs are recorded separately from the 201 cases above. Its default sweep includes commands outside some deployment bounds.

```bash
python scripts/stride_control/verify_package.py submission
python scripts/stride_control/qualify_sprint.py --policies submission/final.pt \
  --out analysis/reproduce_v2_fast --final \
  --seeds 6101 6301 6503 6701 6907 7103 7307 7507 8101 8303
python scripts/stride_control/full_battery.py --policies submission/final.pt \
  --command 5.5 --out analysis/reproduce_v2_full55
python -m backtester.terrain_suite --tier regression --split holdout \
  --out analysis/reproduce_v2_terrain.json
python -m backtester --policy submission/final.pt \
  --suite analysis/reproduce_v2_terrain.json --mode nominal --seed 12347 \
  --out analysis/reproduce_v2_terrain
python scripts/stride_control/train_traction.py \
  --dataset lineage/stride_control_v2/gate/dataset.npz \
  --out analysis/reproduce_v2_gate
```

## Artifact checksums

- `final.pt`: `d5cc0b522059fef297b5b3b35db556ec3cda9b3fa4631c58ddb7f86860ae049d`
- `final_weights.pt`: `493612a75d3b3ebbe2f7ca8a692f4f365243fe1959ad47ab8f2c06fa13788bc0`

The manifest and [verification records](verification/) link the tested pre-sanitization export to these deployment bytes. This is a candidate for team review; the limitations above remain part of the reported result.
