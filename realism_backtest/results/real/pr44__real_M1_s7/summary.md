# Backtest: 20261130T185739Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13469; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.774/100.
- Grades: GOOD 388, WATCH 6814, POOR 6267.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 43.778 | 0.500 |
| Body stability | 84.589 | 0.250 |
| Action smoothness | 29.783 | 0.100 |
| Actuator headroom | 98.399 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 8.324 m/s | 0.721 |
| speed_terrain | 19 | 5.3% | 6.762 m/s | 0.758 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 6 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 56.678 | 44.121 | 0.337 | 0.761 | 2.943 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 62.803 | 53.356 | 0.260 | 0.681 | 3.105 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 62.082 | 48.825 | 0.346 | 0.751 | 4.039 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 60.494 | 46.653 | 0.323 | 0.737 | 3.594 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 59.259 | 44.400 | 0.344 | 0.769 | 3.306 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 60.475 | 49.380 | 0.293 | 0.657 | 3.791 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 59.409 | 46.743 | 0.374 | 0.814 | 3.905 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 62.390 | 47.993 | 0.374 | 0.750 | 4.513 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 63.399 | 52.569 | 0.294 | 0.689 | 3.857 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 61.193 | 46.788 | 0.358 | 0.746 | 4.140 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 57.694 | 43.803 | 0.334 | 0.752 | 2.891 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 57.595 | 45.011 | 0.340 | 0.760 | 2.902 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 55.225 | 43.157 | 0.338 | 0.766 | 2.910 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 84.873 | 66.086 | 0.479 | 0.597 | 0.885 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 67.793 | 50.061 | 0.539 | 0.841 | 2.258 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 59.591 | 47.712 | 0.259 | 0.675 | 3.051 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 61.341 | 52.279 | 0.463 | 0.910 | 3.506 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 59.025 | 47.533 | 0.326 | 0.752 | 2.908 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 58.313 | 41.745 | 0.374 | 0.796 | 3.936 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 66.618 | 42.629 | 0.388 | 0.840 | 3.802 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 59.552 | 41.193 | 0.375 | 0.801 | 3.303 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.291 | 5.295 | 3.104 | 6.725 | 2.417 | 6.827 |
| vx_err_rms | 21 | 3.312 | 3.306 | 2.258 | 4.14 | 0.8851 | 4.513 |
| pitch_abs_max | 21 | 0.2547 | 0.2476 | 0.181 | 0.3558 | 0.176 | 0.3908 |
| saturated_frac_worst_joint | 21 | 0.4391 | 0.4652 | 0.265 | 0.5493 | 0.02894 | 0.5569 |
| energy_J | 21 | 1.25e+04 | 1.32e+04 | 2867 | 1.896e+04 | 2036 | 2.124e+04 |
| action_score_mean_0_100 | 21 | 61.7 | 60.48 | 56.68 | 67.79 | 55.22 | 84.87 |
| action_score_p10_0_100 | 21 | 47.72 | 46.79 | 41.74 | 53.36 | 41.19 | 66.09 |
| mean_vx_body_mps | 21 | 5.296 | 5.299 | 3.11 | 6.729 | 2.421 | 6.833 |
| max_sustained_forward_2s_mps | 21 | 6.911 | 6.717 | 4.096 | 8.718 | 2.794 | 8.781 |
| cot_abs | 21 | 0.7544 | 0.752 | 0.6566 | 0.8405 | 0.5971 | 0.9096 |
| cot_positive | 21 | 0.5562 | 0.5502 | 0.4701 | 0.6864 | 0.4667 | 0.6899 |
| cot_signed | 21 | 0.358 | 0.3435 | 0.2596 | 0.4789 | 0.2587 | 0.5392 |
| finish_cot_abs | 10 | 0.7611 | 0.7717 | 0.6358 | 0.8892 | 0.5991 | 0.9285 |
| finish_cot_signed | 10 | 0.3727 | 0.3449 | 0.2607 | 0.513 | 0.2596 | 0.5397 |
| finish_100m_s | 8 | 16.02 | 15.46 | 15.02 | 18.19 | 15 | 19.12 |
| time_to_80pct_command_s | 21 | 5.398 | 4.691 | 3.561 | 10.75 | 1.05 | 15.6 |
| max_command_overspeed_mps | 21 | 0.2449 | 0 | 0 | 0.8338 | 0 | 0.8849 |
