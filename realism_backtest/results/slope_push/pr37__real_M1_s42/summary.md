# Backtest: 20261130T191342Z

- Mode: **nominal**
- Started: 2026-11-30T19:13:42+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 54 completed (0.0%; 95% CI 0.0%–6.6%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 18/54 attempted (execution errors count as failures)
- Instrumented safety passes: 52/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 29136; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 73.355/100.
- Grades: GOOD 12443, WATCH 8722, POOR 7971.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 58.499 | 0.500 |
| Body stability | 87.874 | 0.250 |
| Action smoothness | 73.378 | 0.100 |
| Actuator headroom | 98.661 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 33.3% | 1.914 m/s | 0.808 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 11 |
| insufficient_progress | 9 |
| push_recovery_not_settled | 1 |
| safety:self_collision | 2 |
| tracking_tolerance_exceeded | 31 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | True | 84.673 | 81.419 | 0.663 | 0.702 | 0.266 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | True | 81.563 | 76.996 | 0.838 | 0.904 | 0.954 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 67.200 | 66.303 | 1.458 | 1.791 | 0.863 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 75.356 | 65.800 | 1.023 | 1.112 | 1.289 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 64.446 | 63.929 | 1.094 | 1.781 | 0.946 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | True | False | 65.134 | 62.967 | 1.360 | 1.508 | 2.031 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 84.725 | 83.477 | -0.001 | 0.074 | 0.177 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | False | 58.012 | 47.400 | 0.179 | 0.418 | 1.480 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 77.287 | 68.738 | -0.058 | 0.180 | 0.314 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | False | 49.507 | 40.125 | 0.084 | 0.409 | 2.305 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | True | False | 67.672 | 54.713 | -0.111 | 0.250 | 0.639 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | False | 42.034 | 34.534 | -0.007 | 0.500 | 3.485 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | True | False | 56.177 | 46.019 | 0.226 | 0.611 | 0.777 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | True | False | 42.483 | 36.692 | 0.232 | 0.890 | 1.106 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | False | 76.045 | 68.787 | 0.782 | 0.906 | 0.445 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | True | 73.414 | 67.565 | 0.777 | 1.116 | 0.350 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | True | 97.228 | 95.428 | n/a | n/a | 0.016 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | False | 95.366 | 90.770 | n/a | n/a | 0.043 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | True | False | 94.195 | 86.328 | n/a | n/a | 0.071 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | True | 96.245 | 92.199 | n/a | n/a | 0.032 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | True | 97.533 | 94.696 | n/a | n/a | 0.017 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | True | 96.678 | 93.347 | n/a | n/a | 0.022 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | True | False | 94.117 | 84.694 | n/a | n/a | 0.054 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | True | 96.841 | 94.128 | n/a | n/a | 0.018 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | True | 97.687 | 94.855 | n/a | n/a | 0.014 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | True | 96.868 | 93.842 | n/a | n/a | 0.017 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | True | False | 95.089 | 85.322 | n/a | n/a | 0.033 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | True | 72.225 | 67.423 | 0.483 | 0.523 | 0.510 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | True | 71.217 | 55.766 | 0.413 | 0.579 | 0.670 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | True | 68.716 | 56.605 | 0.362 | 0.567 | 0.730 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 89.902 | 86.646 | n/a | n/a | 0.085 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | True | False | 61.937 | 62.348 | n/a | n/a | 1.053 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | True | False | 46.124 | 38.850 | -0.179 | 0.401 | 2.286 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 63.669 | 63.473 | 1.047 | 2.400 | 0.974 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | True | False | 63.129 | 62.939 | n/a | n/a | 0.997 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 46.063 | 44.838 | n/a | n/a | 5.392 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | False | False | 39.756 | 31.967 | n/a | n/a | 6.292 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | False | False | 44.119 | 33.508 | n/a | n/a | 3.608 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | True | False | 37.732 | 33.817 | 0.181 | 1.017 | 1.194 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | True | False | 49.418 | 46.250 | 0.038 | 0.483 | 0.960 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | True | 96.877 | 92.881 | n/a | n/a | 0.018 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | True | 96.811 | 92.367 | n/a | n/a | 0.015 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | True | False | 92.124 | 78.846 | n/a | n/a | 0.157 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 57.331 | 44.324 | 0.417 | 0.803 | 1.192 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | True | False | 93.437 | 82.346 | n/a | n/a | 0.091 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 58.509 | 47.583 | 0.368 | 0.709 | 1.240 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | True | False | 92.666 | 76.691 | n/a | n/a | 0.081 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | False | 58.590 | 47.776 | 0.346 | 0.652 | 1.356 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 95.397 | 89.665 | n/a | n/a | 0.113 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | True | 95.993 | 93.064 | n/a | n/a | 0.029 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | True | False | 85.791 | 56.164 | n/a | n/a | 0.267 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 81.979 | 73.174 | n/a | n/a | 0.191 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | False | 59.891 | 48.689 | 0.399 | 0.708 | 0.805 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | False | 62.825 | 51.403 | 0.354 | 0.639 | 0.785 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.543 | 0.3976 | -0.01024 | 5.507 | -4.045 | 8.591 |
| vx_err_rms | 54 | 0.9047 | 0.5747 | 0.01639 | 3.528 | 0.01436 | 6.292 |
| pitch_abs_max | 54 | 0.2556 | 0.2273 | 0.01577 | 0.6237 | 0.00913 | 0.7413 |
| saturated_frac_worst_joint | 54 | 0.294 | 0.006 | 0 | 0.991 | 0 | 0.996 |
| energy_J | 54 | 2655 | 502.2 | 37.48 | 8361 | 27.73 | 8600 |
| action_score_mean_0_100 | 54 | 74.18 | 74.38 | 42.33 | 97 | 37.73 | 97.69 |
| action_score_p10_0_100 | 54 | 67.23 | 66.86 | 34.28 | 94.33 | 31.97 | 95.43 |
| mean_vx_body_mps | 54 | 1.545 | 0.398 | -0.01023 | 5.512 | -4.051 | 8.599 |
| max_sustained_forward_2s_mps | 54 | 1.914 | 0.5048 | 0.01547 | 6.13 | 0 | 11.84 |
| cot_abs | 28 | 0.8084 | 0.6771 | 0.2045 | 1.788 | 0.07395 | 2.4 |
| cot_positive | 28 | 0.6322 | 0.5205 | 0.06406 | 1.559 | 0.03656 | 1.724 |
| cot_signed | 28 | 0.456 | 0.3648 | -0.09231 | 1.267 | -0.1787 | 1.458 |
| time_to_80pct_command_s | 25 | 1.234 | 0.665 | 0.1589 | 3.701 | 0.133 | 7.639 |
| max_command_overspeed_mps | 54 | 0.7544 | 0 | 0 | 3.8 | 0 | 9.945 |
