# Backtest: 20261130T185719Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:19+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 11606; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 51.377/100.
- Grades: GOOD 44, WATCH 3005, POOR 8557.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 32.959 | 0.500 |
| Body stability | 80.342 | 0.250 |
| Action smoothness | 11.636 | 0.100 |
| Actuator headroom | 90.991 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 8.943 m/s | 0.993 |
| speed_terrain | 19 | 0.0% | 7.481 m/s | 1.038 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 9 |
| terrain_coverage_exit | 10 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 48.424 | 36.895 | 0.358 | 1.091 | 2.449 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 47.416 | 36.309 | 0.287 | 0.896 | 2.675 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 49.840 | 35.115 | 0.393 | 1.125 | 3.189 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 58.141 | 43.561 | 0.356 | 0.914 | 4.535 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 47.680 | 35.433 | 0.377 | 1.103 | 2.930 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 47.319 | 35.396 | 0.348 | 0.952 | 3.215 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 53.713 | 36.200 | 0.376 | 1.076 | 3.477 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 58.413 | 44.575 | 0.364 | 0.955 | 4.243 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 56.465 | 39.849 | 0.358 | 0.940 | 4.486 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 47.743 | 34.702 | 0.391 | 1.142 | 3.058 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 51.704 | 39.203 | 0.353 | 1.057 | 3.214 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 48.722 | 36.686 | 0.359 | 1.093 | 2.486 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 48.526 | 35.928 | 0.361 | 1.104 | 2.448 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | False | 70.565 | 53.662 | 0.327 | 0.801 | 0.881 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 60.602 | 51.222 | 0.342 | 0.912 | 1.939 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 47.757 | 34.172 | 0.246 | 0.921 | 2.632 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 50.795 | 38.967 | 0.461 | 1.253 | 2.851 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 47.673 | 36.491 | 0.339 | 1.016 | 3.198 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 47.208 | 35.141 | 0.371 | 1.095 | 2.861 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 54.697 | 38.814 | 0.417 | 1.136 | 4.443 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 51.976 | 37.700 | 0.384 | 1.119 | 3.184 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.864 | 6.259 | 3.482 | 7.52 | 2.527 | 8.154 |
| vx_err_rms | 21 | 3.066 | 3.058 | 1.939 | 4.486 | 0.8805 | 4.535 |
| pitch_abs_max | 21 | 0.2548 | 0.244 | 0.1793 | 0.3421 | 0.1708 | 0.3431 |
| saturated_frac_worst_joint | 21 | 0.5306 | 0.5764 | 0.21 | 0.6381 | 0.07077 | 0.6397 |
| energy_J | 21 | 1.647e+04 | 1.467e+04 | 3142 | 2.553e+04 | 2750 | 2.931e+04 |
| action_score_mean_0_100 | 21 | 52.16 | 49.84 | 47.32 | 60.6 | 47.21 | 70.57 |
| action_score_p10_0_100 | 21 | 38.86 | 36.69 | 34.7 | 51.22 | 34.17 | 53.66 |
| mean_vx_body_mps | 21 | 5.87 | 6.264 | 3.489 | 7.526 | 2.532 | 8.162 |
| max_sustained_forward_2s_mps | 21 | 7.62 | 8.382 | 4.229 | 9.016 | 3.03 | 10.32 |
| cot_abs | 21 | 1.033 | 1.076 | 0.8957 | 1.142 | 0.8006 | 1.253 |
| cot_positive | 21 | 0.6969 | 0.7246 | 0.5836 | 0.7762 | 0.5638 | 0.8569 |
| cot_signed | 21 | 0.3604 | 0.3593 | 0.2872 | 0.4168 | 0.2457 | 0.4611 |
| finish_cot_abs | 10 | 1.026 | 1.061 | 0.847 | 1.202 | 0.8014 | 1.277 |
| finish_cot_signed | 10 | 0.3472 | 0.3545 | 0.2662 | 0.4221 | 0.2472 | 0.4701 |
| finish_100m_s | 8 | 14.74 | 13.75 | 12.71 | 17.49 | 12.33 | 17.68 |
| time_to_80pct_command_s | 18 | 3.212 | 2.984 | 1.462 | 5.898 | 0.9415 | 8.202 |
| max_command_overspeed_mps | 21 | 0.4428 | 0.3531 | 0 | 0.785 | 0 | 2.172 |
