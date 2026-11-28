# Backtest: 20261128T210206Z

- Mode: **nominal**
- Started: 2026-11-28T21:02:06+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 11445; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 51.462/100.
- Grades: GOOD 39, WATCH 2989, POOR 8417.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 33.057 | 0.500 |
| Body stability | 80.515 | 0.250 |
| Action smoothness | 11.585 | 0.100 |
| Actuator headroom | 90.972 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 8.927 m/s | 0.993 |
| speed_terrain | 19 | 0.0% | 7.322 m/s | 1.020 |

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
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 48.587 | 36.883 | 0.356 | 1.090 | 2.448 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 47.411 | 36.109 | 0.286 | 0.896 | 2.678 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 49.229 | 35.253 | 0.399 | 1.134 | 3.218 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 53.357 | 39.223 | 0.365 | 0.940 | 4.272 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 47.681 | 35.115 | 0.372 | 1.099 | 2.911 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 46.959 | 34.705 | 0.343 | 0.949 | 3.153 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 53.604 | 38.115 | 0.389 | 1.073 | 3.605 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 56.819 | 42.556 | 0.356 | 0.908 | 4.362 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 60.439 | 44.540 | 0.313 | 0.787 | 4.706 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 52.845 | 37.689 | 0.388 | 1.070 | 3.622 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 48.722 | 36.824 | 0.351 | 1.079 | 2.471 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 49.063 | 36.969 | 0.360 | 1.092 | 2.485 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 48.978 | 35.891 | 0.361 | 1.101 | 2.451 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | False | 71.658 | 58.091 | 0.325 | 0.779 | 0.906 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 61.291 | 52.384 | 0.339 | 0.908 | 1.930 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 47.757 | 34.172 | 0.246 | 0.921 | 2.632 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 50.567 | 39.503 | 0.462 | 1.248 | 2.836 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 46.229 | 35.097 | 0.335 | 1.046 | 3.034 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 48.844 | 35.696 | 0.385 | 1.117 | 3.128 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 56.942 | 38.764 | 0.419 | 1.073 | 4.648 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 52.273 | 38.089 | 0.355 | 1.056 | 3.184 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.875 | 6.298 | 3.501 | 7.538 | 2.511 | 8.154 |
| vx_err_rms | 21 | 3.08 | 3.034 | 1.93 | 4.648 | 0.9056 | 4.706 |
| pitch_abs_max | 21 | 0.2475 | 0.2379 | 0.1768 | 0.3331 | 0.1694 | 0.3542 |
| saturated_frac_worst_joint | 21 | 0.5387 | 0.5766 | 0.2098 | 0.6389 | 0.06349 | 0.6392 |
| energy_J | 21 | 1.627e+04 | 1.296e+04 | 3128 | 2.546e+04 | 2680 | 2.916e+04 |
| action_score_mean_0_100 | 21 | 52.35 | 49.23 | 46.96 | 61.29 | 46.23 | 71.66 |
| action_score_p10_0_100 | 21 | 39.13 | 36.97 | 34.71 | 52.38 | 34.17 | 58.09 |
| mean_vx_body_mps | 21 | 5.881 | 6.302 | 3.508 | 7.545 | 2.515 | 8.162 |
| max_sustained_forward_2s_mps | 21 | 7.475 | 8.37 | 4.267 | 9.012 | 3.065 | 10.32 |
| cot_abs | 21 | 1.017 | 1.07 | 0.7871 | 1.134 | 0.7785 | 1.248 |
| cot_positive | 21 | 0.6874 | 0.7152 | 0.5519 | 0.7665 | 0.5501 | 0.8549 |
| cot_signed | 21 | 0.3573 | 0.3565 | 0.286 | 0.4188 | 0.2457 | 0.462 |
| finish_cot_abs | 10 | 1.025 | 1.079 | 0.8357 | 1.198 | 0.7806 | 1.271 |
| finish_cot_signed | 10 | 0.3452 | 0.3482 | 0.2657 | 0.4221 | 0.2472 | 0.4708 |
| finish_100m_s | 8 | 14.06 | 13.53 | 12.69 | 16.2 | 12.33 | 16.21 |
| time_to_80pct_command_s | 17 | 2.917 | 2.945 | 1.436 | 4.098 | 0.9635 | 5.461 |
| max_command_overspeed_mps | 21 | 0.4214 | 0.2762 | 0 | 0.8209 | 0 | 2.172 |
