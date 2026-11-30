# Backtest: 20261130T191241Z

- Mode: **nominal**
- Started: 2026-11-30T19:12:41+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 54 completed (0.0%; 95% CI 0.0%–6.6%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 23/54 attempted (execution errors count as failures)
- Instrumented safety passes: 54/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 29446; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 74.635/100.
- Grades: GOOD 12501, WATCH 10683, POOR 6262.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 60.512 | 0.500 |
| Body stability | 88.433 | 0.250 |
| Action smoothness | 74.825 | 0.100 |
| Actuator headroom | 98.590 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 42.6% | 1.725 m/s | 0.744 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 11 |
| insufficient_progress | 8 |
| push_recovery_not_settled | 1 |
| tracking_tolerance_exceeded | 26 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | True | 84.673 | 81.419 | 0.663 | 0.702 | 0.266 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | True | 80.597 | 76.708 | 0.845 | 0.885 | 0.826 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 67.200 | 66.303 | 1.458 | 1.791 | 0.863 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | True | 78.204 | 76.517 | 1.009 | 1.066 | 1.077 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 64.446 | 63.929 | 1.094 | 1.781 | 0.946 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | True | False | 74.126 | 65.906 | 1.263 | 1.348 | 1.424 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 84.725 | 83.477 | -0.001 | 0.074 | 0.177 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | True | 61.020 | 48.250 | 0.203 | 0.519 | 0.837 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 77.287 | 68.738 | -0.058 | 0.180 | 0.314 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | True | 62.107 | 50.160 | 0.109 | 0.432 | 1.075 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | True | False | 67.672 | 54.713 | -0.111 | 0.250 | 0.639 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | False | 62.933 | 52.044 | 0.030 | 0.284 | 1.436 |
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
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | True | 63.053 | 59.132 | 0.497 | 0.539 | 0.480 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | True | 62.163 | 56.308 | 0.428 | 0.475 | 0.497 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | True | 62.912 | 55.056 | 0.380 | 0.432 | 0.515 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 89.902 | 86.646 | n/a | n/a | 0.085 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | True | False | 61.937 | 62.348 | n/a | n/a | 1.053 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | True | False | 46.124 | 38.850 | -0.179 | 0.401 | 2.286 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 63.669 | 63.473 | 1.047 | 2.400 | 0.974 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | True | False | 63.129 | 62.939 | n/a | n/a | 0.997 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 46.063 | 44.838 | n/a | n/a | 5.392 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | True | False | 45.581 | 37.028 | 0.010 | 0.189 | 5.824 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | True | True | 59.223 | 46.605 | 0.033 | 0.389 | 0.917 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | True | False | 37.732 | 33.817 | 0.181 | 1.017 | 1.194 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | True | False | 49.418 | 46.250 | 0.038 | 0.483 | 0.960 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | True | 96.877 | 92.881 | n/a | n/a | 0.018 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | True | 96.811 | 92.367 | n/a | n/a | 0.015 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | True | False | 92.124 | 78.846 | n/a | n/a | 0.157 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 66.590 | 52.925 | 0.406 | 0.790 | 1.276 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | True | False | 93.437 | 82.346 | n/a | n/a | 0.091 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 65.736 | 53.222 | 0.374 | 0.656 | 1.364 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | True | False | 92.666 | 76.691 | n/a | n/a | 0.081 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | False | 65.496 | 53.854 | 0.374 | 0.626 | 1.695 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 95.397 | 89.665 | n/a | n/a | 0.113 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | True | 95.993 | 93.064 | n/a | n/a | 0.029 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | True | False | 85.791 | 56.164 | n/a | n/a | 0.267 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 81.979 | 73.174 | n/a | n/a | 0.191 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | False | 68.050 | 58.552 | 0.413 | 0.580 | 0.729 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | True | 67.580 | 60.231 | 0.380 | 0.522 | 0.712 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.394 | 0.3976 | -0.01024 | 4.335 | -4.045 | 8.14 |
| vx_err_rms | 54 | 0.7556 | 0.4881 | 0.01639 | 1.902 | 0.01436 | 5.824 |
| pitch_abs_max | 54 | 0.2455 | 0.2357 | 0.01577 | 0.5648 | 0.00913 | 0.6313 |
| saturated_frac_worst_joint | 54 | 0.2846 | 0.006 | 0 | 0.985 | 0 | 0.9958 |
| energy_J | 54 | 2339 | 502.2 | 37.48 | 7149 | 27.73 | 8325 |
| action_score_mean_0_100 | 54 | 75.67 | 75.09 | 45.89 | 97 | 37.73 | 97.69 |
| action_score_p10_0_100 | 54 | 68.89 | 66.93 | 38.21 | 94.33 | 33.82 | 95.43 |
| mean_vx_body_mps | 54 | 1.395 | 0.398 | -0.01023 | 4.34 | -4.051 | 8.151 |
| max_sustained_forward_2s_mps | 54 | 1.725 | 0.5048 | 0.01547 | 4.919 | 0 | 11.67 |
| cot_abs | 30 | 0.7444 | 0.5953 | 0.1839 | 1.787 | 0.07395 | 2.4 |
| cot_positive | 30 | 0.5873 | 0.4981 | 0.06488 | 1.541 | 0.03656 | 1.724 |
| cot_signed | 30 | 0.4302 | 0.3771 | -0.08699 | 1.187 | -0.1787 | 1.458 |
| time_to_80pct_command_s | 25 | 1.057 | 0.6875 | 0.1589 | 2.701 | 0.133 | 4.003 |
| max_command_overspeed_mps | 54 | 0.5515 | 0 | 0 | 1.829 | 0 | 9.361 |
