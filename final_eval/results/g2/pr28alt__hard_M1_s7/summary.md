# Backtest: 20261128T211828Z

- Mode: **nominal**
- Started: 2026-11-28T21:18:28+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14516; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.492/100.
- Grades: GOOD 200, WATCH 7259, POOR 7057.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 44.635 | 0.500 |
| Body stability | 86.371 | 0.250 |
| Action smoothness | 17.645 | 0.100 |
| Actuator headroom | 98.784 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.451 m/s | 0.813 |
| speed_terrain | 19 | 10.5% | 5.627 m/s | 0.873 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 8 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 63.827 | 56.201 | 0.336 | 0.969 | 3.593 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 59.145 | 54.420 | 0.235 | 0.658 | 3.617 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 56.338 | 46.196 | 0.296 | 0.797 | 3.420 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 58.661 | 51.300 | 0.310 | 0.921 | 4.303 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 58.844 | 49.573 | 0.288 | 0.791 | 3.289 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 58.194 | 50.247 | 0.243 | 0.668 | 3.636 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 56.913 | 46.108 | 0.302 | 0.822 | 3.526 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 58.524 | 51.704 | 0.311 | 0.921 | 4.383 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 60.967 | 55.248 | 0.274 | 0.763 | 4.443 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 56.476 | 47.818 | 0.288 | 0.780 | 3.396 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 62.943 | 55.980 | 0.325 | 0.949 | 3.594 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 62.876 | 55.693 | 0.338 | 0.966 | 3.587 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 62.997 | 55.456 | 0.339 | 0.971 | 3.639 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 69.787 | 57.614 | 0.566 | 0.803 | 0.831 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 61.269 | 48.164 | 0.560 | 0.915 | 1.942 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 61.619 | 50.112 | 0.237 | 0.762 | 3.200 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 59.753 | 54.209 | 0.441 | 1.072 | 4.373 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 55.033 | 48.618 | 0.310 | 0.928 | 3.425 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 57.971 | 47.059 | 0.287 | 0.818 | 3.594 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 64.488 | 45.301 | 0.315 | 0.977 | 3.737 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 60.895 | 52.733 | 0.360 | 0.957 | 3.991 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.699 | 4.995 | 3.049 | 5.451 | 2.805 | 5.541 |
| vx_err_rms | 21 | 3.501 | 3.594 | 1.942 | 4.383 | 0.8314 | 4.443 |
| pitch_abs_max | 21 | 0.172 | 0.1739 | 0.1262 | 0.2289 | 0.07919 | 0.2949 |
| saturated_frac_worst_joint | 21 | 0.2373 | 0.2327 | 0.1709 | 0.4274 | 0.09767 | 0.4632 |
| energy_J | 21 | 1.372e+04 | 9682 | 3130 | 2.34e+04 | 2738 | 2.628e+04 |
| action_score_mean_0_100 | 21 | 60.36 | 59.75 | 56.34 | 64.49 | 55.03 | 69.79 |
| action_score_p10_0_100 | 21 | 51.42 | 51.3 | 46.11 | 56.2 | 45.3 | 57.61 |
| mean_vx_body_mps | 21 | 4.704 | 4.998 | 3.049 | 5.454 | 2.81 | 5.546 |
| max_sustained_forward_2s_mps | 21 | 5.61 | 5.633 | 4.065 | 6.727 | 3.43 | 6.727 |
| cot_abs | 21 | 0.8671 | 0.9154 | 0.668 | 0.9774 | 0.6581 | 1.072 |
| cot_positive | 21 | 0.5993 | 0.616 | 0.4553 | 0.7377 | 0.4467 | 0.7563 |
| cot_signed | 21 | 0.3315 | 0.3098 | 0.2367 | 0.5599 | 0.2353 | 0.5664 |
| finish_cot_abs | 10 | 0.9268 | 0.9791 | 0.7167 | 1.081 | 0.6726 | 1.137 |
| finish_cot_signed | 10 | 0.3788 | 0.3488 | 0.2399 | 0.5652 | 0.2395 | 0.5691 |
| finish_100m_s | 8 | 20.97 | 20.66 | 19.19 | 23.88 | 18.55 | 25.49 |
| time_to_80pct_command_s | 7 | 5.598 | 6.483 | 0.9531 | 8.642 | 0.6 | 8.684 |
| max_command_overspeed_mps | 21 | 0.03904 | 0 | 0 | 0 | 0 | 0.8198 |
