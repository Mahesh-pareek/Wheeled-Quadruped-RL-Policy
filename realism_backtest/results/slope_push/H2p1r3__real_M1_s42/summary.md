# Backtest: 20261130T191221Z

- Mode: **nominal**
- Started: 2026-11-30T19:12:21+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 2 / 54 completed (3.7%; 95% CI 1.0%–12.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 19/54 attempted (execution errors count as failures)
- Instrumented safety passes: 50/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 27598; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 74.935/100.
- Grades: GOOD 11324, WATCH 8782, POOR 7492.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 60.966 | 0.500 |
| Body stability | 87.967 | 0.250 |
| Action smoothness | 75.802 | 0.100 |
| Actuator headroom | 99.201 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 35.2% | 1.478 m/s | 0.798 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 11 |
| insufficient_progress | 12 |
| safety:self_collision | 2 |
| safety:tilt_over_70_deg | 2 |
| tracking_tolerance_exceeded | 28 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |
| tilt_over_70_deg | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | False | 79.651 | 79.269 | 0.652 | 0.703 | 0.389 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | True | 67.145 | 65.961 | 0.858 | 0.915 | 1.066 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 73.696 | 73.039 | 0.986 | 1.108 | 0.632 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 64.467 | 52.858 | 1.085 | 1.437 | 1.574 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 62.854 | 56.189 | n/a | n/a | 1.202 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | True | False | 58.014 | 47.749 | 1.417 | 2.032 | 1.974 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 90.506 | 89.573 | -0.019 | 0.126 | 0.129 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | False | 65.564 | 56.457 | 0.212 | 0.300 | 0.954 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 63.333 | 53.105 | -0.064 | 0.267 | 0.407 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | False | 62.195 | 52.052 | 0.111 | 0.277 | 1.269 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | False | False | 61.676 | 50.357 | n/a | n/a | 0.648 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | False | 46.345 | 38.687 | 0.016 | 0.440 | 3.293 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | True | False | 55.980 | 49.798 | 0.295 | 0.774 | 1.048 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | True | False | 49.316 | 42.621 | 0.212 | 0.704 | 1.468 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | False | 76.459 | 74.381 | 0.759 | 0.873 | 0.410 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | True | 77.073 | 73.346 | 0.698 | 0.804 | 0.304 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | True | 96.907 | 94.643 | n/a | n/a | 0.024 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | False | 95.025 | 86.587 | n/a | n/a | 0.042 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | True | False | 93.742 | 85.862 | n/a | n/a | 0.068 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | True | 96.154 | 91.962 | n/a | n/a | 0.029 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | True | 97.083 | 93.670 | n/a | n/a | 0.026 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | True | 96.547 | 93.207 | n/a | n/a | 0.028 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | True | False | 92.391 | 76.613 | n/a | n/a | 0.060 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | True | 96.533 | 92.883 | n/a | n/a | 0.025 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | True | 97.517 | 94.481 | n/a | n/a | 0.022 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | True | 96.560 | 92.501 | n/a | n/a | 0.025 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | True | False | 93.830 | 82.943 | n/a | n/a | 0.045 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | True | 70.738 | 56.683 | 0.471 | 0.660 | 0.689 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | True | 70.199 | 55.046 | 0.417 | 0.617 | 0.645 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | True | 70.272 | 53.492 | 0.369 | 0.578 | 0.640 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 93.449 | 81.726 | n/a | n/a | 0.089 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | True | False | 49.589 | 49.039 | n/a | n/a | 2.273 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | False | False | 58.884 | 48.770 | n/a | n/a | 0.363 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 69.898 | 64.206 | 1.262 | 1.657 | 0.734 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | True | False | 68.528 | 65.312 | 1.083 | 1.917 | 0.584 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 47.211 | 45.860 | n/a | n/a | 5.726 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | False | False | 50.789 | 42.715 | n/a | n/a | 1.732 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | False | False | 50.690 | 44.839 | n/a | n/a | 4.062 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | True | False | 36.961 | 33.678 | 0.124 | 0.789 | 2.475 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | True | False | 54.888 | 43.751 | 0.089 | 0.410 | 1.442 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | True | 96.676 | 92.597 | n/a | n/a | 0.025 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | True | 96.572 | 91.499 | n/a | n/a | 0.025 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | True | False | 91.932 | 75.212 | n/a | n/a | 0.128 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 61.630 | 49.473 | 0.414 | 0.734 | 1.176 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | True | False | 91.481 | 73.463 | n/a | n/a | 0.092 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 61.784 | 48.520 | 0.363 | 0.654 | 1.232 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | True | False | 91.443 | 72.700 | n/a | n/a | 0.077 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | True | 61.079 | 45.636 | 0.353 | 0.650 | 1.523 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 95.058 | 85.741 | n/a | n/a | 0.119 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | True | 95.535 | 90.448 | n/a | n/a | 0.034 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | True | False | 81.131 | 53.426 | n/a | n/a | 0.351 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 83.814 | 75.520 | n/a | n/a | 0.134 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | False | 63.605 | 49.396 | 0.408 | 0.700 | 0.718 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | True | 66.391 | 49.063 | 0.358 | 0.635 | 0.722 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.19 | 0.5378 | -0.1865 | 4.204 | -4.342 | 5.942 |
| vx_err_rms | 54 | 0.8328 | 0.497 | 0.02479 | 2.762 | 0.02243 | 5.726 |
| pitch_abs_max | 54 | 0.3243 | 0.2858 | 0.0138 | 0.9318 | 0.01078 | 1.13 |
| saturated_frac_worst_joint | 54 | 0.1555 | 0.001833 | 0 | 0.5177 | 0 | 0.5325 |
| energy_J | 54 | 2410 | 597.8 | 39.78 | 7612 | 33.46 | 8994 |
| action_score_mean_0_100 | 54 | 74.76 | 70.51 | 48.58 | 96.76 | 36.96 | 97.52 |
| action_score_p10_0_100 | 54 | 66.27 | 64.76 | 42.68 | 93.37 | 33.68 | 94.64 |
| mean_vx_body_mps | 54 | 1.192 | 0.5383 | -0.187 | 4.208 | -4.348 | 5.948 |
| max_sustained_forward_2s_mps | 54 | 1.478 | 0.4251 | 0 | 5.173 | 0 | 7.021 |
| cot_abs | 26 | 0.7985 | 0.7017 | 0.2696 | 1.852 | 0.1262 | 2.032 |
| cot_positive | 26 | 0.6479 | 0.5257 | 0.1246 | 1.49 | 0.05383 | 1.724 |
| cot_signed | 26 | 0.4974 | 0.3884 | -0.00985 | 1.218 | -0.06408 | 1.417 |
| time_to_80pct_command_s | 20 | 0.6924 | 0.586 | 0.1662 | 1.674 | 0.142 | 1.861 |
| max_command_overspeed_mps | 54 | 0.4295 | 0 | 0 | 1.853 | 0 | 4.261 |
