# Backtest: 20261130T185739Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 1 / 21 completed (4.8%; 95% CI 0.8%–22.7%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 17/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13065; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.198/100.
- Grades: GOOD 10, WATCH 4729, POOR 8326.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 41.069 | 0.500 |
| Body stability | 79.518 | 0.250 |
| Action smoothness | 16.962 | 0.100 |
| Actuator headroom | 93.918 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.534 m/s | 0.835 |
| speed_terrain | 19 | 0.0% | 5.576 m/s | 0.908 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 10 |
| insufficient_progress | 6 |
| safety:self_collision | 3 |
| safety:tilt_over_70_deg | 1 |
| terrain_coverage_exit | 8 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 3 |
| tilt_over_70_deg | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 60.555 | 52.752 | 0.374 | 0.923 | 2.794 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 58.769 | 49.787 | 0.301 | 0.746 | 2.951 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 54.892 | 45.861 | 0.379 | 0.914 | 3.385 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | False | False | 45.247 | 34.607 | n/a | n/a | 4.084 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 54.750 | 44.852 | 0.385 | 0.911 | 3.533 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 56.538 | 45.421 | 0.289 | 0.764 | 2.966 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 51.668 | 41.758 | 0.392 | 0.944 | 3.405 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 50.628 | 39.722 | 0.358 | 0.905 | 3.154 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 52.677 | 42.467 | 0.310 | 0.779 | 3.263 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 53.410 | 42.942 | 0.348 | 0.875 | 3.058 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 60.242 | 52.233 | 0.366 | 0.906 | 2.770 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 59.891 | 51.498 | 0.378 | 0.925 | 2.841 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 60.776 | 53.183 | 0.378 | 0.930 | 2.833 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | False | False | 71.237 | 63.588 | n/a | n/a | 1.045 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | False | False | 63.798 | 55.879 | n/a | n/a | 2.435 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 58.406 | 47.941 | 0.281 | 0.823 | 2.297 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 60.702 | 53.830 | 0.496 | 1.043 | 3.477 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | False | False | 51.781 | 41.793 | n/a | n/a | 6.245 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 55.488 | 45.777 | 0.373 | 0.895 | 3.311 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 47.334 | 36.019 | 0.469 | 1.058 | 4.231 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 57.596 | 45.232 | 0.399 | 0.945 | 3.096 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.209 | 5.615 | 2.669 | 6.016 | 2.343 | 6.688 |
| vx_err_rms | 21 | 3.199 | 3.096 | 2.297 | 4.231 | 1.045 | 6.245 |
| pitch_abs_max | 21 | 0.1787 | 0.1813 | 0.1051 | 0.2231 | 0.1001 | 0.3433 |
| saturated_frac_worst_joint | 21 | 0.9833 | 0.9992 | 0.9938 | 0.9994 | 0.6773 | 0.9995 |
| energy_J | 21 | 1.514e+04 | 1.804e+04 | 1370 | 2.184e+04 | 1292 | 2.434e+04 |
| action_score_mean_0_100 | 21 | 56.49 | 56.54 | 47.33 | 63.8 | 45.25 | 71.24 |
| action_score_p10_0_100 | 21 | 47.01 | 45.78 | 36.02 | 55.88 | 34.61 | 63.59 |
| mean_vx_body_mps | 21 | 5.217 | 5.62 | 2.684 | 6.023 | 2.355 | 6.695 |
| max_sustained_forward_2s_mps | 21 | 5.668 | 6.458 | 0 | 6.728 | 0 | 7.303 |
| cot_abs | 17 | 0.8991 | 0.9106 | 0.7604 | 1.046 | 0.7462 | 1.058 |
| cot_positive | 17 | 0.6341 | 0.6463 | 0.5259 | 0.7647 | 0.5237 | 0.7693 |
| cot_signed | 17 | 0.3691 | 0.3744 | 0.2873 | 0.4743 | 0.281 | 0.4956 |
| finish_cot_abs | 8 | 0.9064 | 0.9211 | 0.7753 | 1.014 | 0.7469 | 1.054 |
| finish_cot_signed | 8 | 0.3691 | 0.3744 | 0.2893 | 0.4594 | 0.2827 | 0.5009 |
| finish_100m_s | 8 | 17.07 | 16.98 | 15.62 | 18.79 | 15.03 | 19.55 |
| time_to_80pct_command_s | 10 | 5.296 | 6.087 | 0.9438 | 8.812 | 0.6605 | 9.517 |
| max_command_overspeed_mps | 21 | 0.04149 | 0 | 0 | 0.1519 | 0 | 0.7193 |
