# Backtest: 20261130T191301Z

- Mode: **nominal**
- Started: 2026-11-30T19:13:02+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 15 / 54 completed (27.8%; 95% CI 17.6%–40.9%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 6/54 attempted (execution errors count as failures)
- Instrumented safety passes: 38/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 23503; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 74.404/100.
- Grades: GOOD 8397, WATCH 11303, POOR 3803.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 61.138 | 0.500 |
| Body stability | 87.647 | 0.250 |
| Action smoothness | 71.388 | 0.100 |
| Actuator headroom | 98.562 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 11.1% | 1.537 m/s | 0.833 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 21 |
| insufficient_progress | 13 |
| push_recovery_not_settled | 8 |
| safety:self_collision | 1 |
| safety:tilt_over_70_deg | 15 |
| tracking_tolerance_exceeded | 35 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |
| tilt_over_70_deg | 15 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | True | 78.848 | 75.744 | 0.693 | 0.847 | 0.298 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | False | 67.279 | 61.251 | 0.907 | 1.138 | 0.819 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 72.209 | 68.693 | 1.018 | 1.319 | 0.540 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 61.744 | 55.569 | 1.248 | 1.574 | 1.447 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 64.918 | 63.702 | 2.699 | 3.545 | 0.883 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | False | False | 60.336 | 54.075 | n/a | n/a | 2.016 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 79.455 | 76.718 | 0.013 | 0.221 | 0.357 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | True | 78.258 | 70.878 | 0.166 | 0.283 | 0.581 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 75.210 | 71.758 | -0.065 | 0.233 | 0.450 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | True | 72.773 | 65.022 | 0.077 | 0.233 | 0.655 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | True | False | 69.722 | 66.217 | -0.129 | 0.265 | 0.587 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | True | 67.171 | 58.248 | -0.004 | 0.242 | 0.901 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | False | False | 51.725 | 37.949 | n/a | n/a | 0.873 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | False | False | 45.534 | 33.919 | n/a | n/a | 1.341 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | False | 72.451 | 68.883 | 1.064 | 1.346 | 0.568 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | False | 70.554 | 67.657 | 1.237 | 1.545 | 0.650 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | False | 93.066 | 89.982 | n/a | n/a | 0.039 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | False | 91.322 | 84.297 | n/a | n/a | 0.050 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | False | False | 86.058 | 44.442 | n/a | n/a | 0.092 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | False | 92.561 | 86.583 | n/a | n/a | 0.034 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | False | 92.973 | 89.320 | n/a | n/a | 0.041 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | False | 92.739 | 87.998 | n/a | n/a | 0.031 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | False | False | 85.009 | 47.775 | n/a | n/a | 0.080 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | False | 92.983 | 87.447 | n/a | n/a | 0.030 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | False | 93.259 | 89.446 | n/a | n/a | 0.035 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | False | 93.195 | 87.241 | n/a | n/a | 0.027 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | False | False | 84.752 | 51.530 | n/a | n/a | 0.082 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | False | 74.965 | 64.206 | 0.457 | 0.649 | 0.615 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | False | 75.741 | 63.237 | 0.409 | 0.552 | 0.615 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | False | 74.731 | 62.580 | 0.375 | 0.491 | 0.642 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 79.963 | 66.221 | n/a | n/a | 0.215 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | False | False | 50.668 | 47.330 | n/a | n/a | 1.998 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | True | False | 62.807 | 59.170 | -0.177 | 0.283 | 0.834 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 60.833 | 56.626 | n/a | n/a | 1.146 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | False | False | 51.247 | 45.819 | n/a | n/a | 2.129 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 43.820 | 41.768 | n/a | n/a | 5.414 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | False | False | 52.272 | 38.001 | n/a | n/a | 3.408 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | False | False | 45.104 | 32.494 | n/a | n/a | 4.204 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | False | False | 44.399 | 34.118 | n/a | n/a | 1.481 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | False | False | 47.363 | 35.115 | n/a | n/a | 1.122 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | False | 93.686 | 87.352 | n/a | n/a | 0.026 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | False | 93.288 | 88.454 | n/a | n/a | 0.025 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | False | False | 87.474 | 59.802 | n/a | n/a | 0.102 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 61.278 | 53.696 | 0.407 | 0.903 | 1.410 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | False | False | 87.049 | 44.832 | n/a | n/a | 0.085 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 65.203 | 58.255 | 0.354 | 0.773 | 1.347 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | False | False | 86.057 | 42.946 | n/a | n/a | 0.091 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | False | 66.520 | 58.784 | 0.323 | 0.698 | 1.274 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 90.517 | 81.147 | n/a | n/a | 0.154 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | False | 89.960 | 84.974 | n/a | n/a | 0.061 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | False | False | 46.409 | 35.459 | n/a | n/a | 1.661 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 60.272 | 55.739 | n/a | n/a | 0.572 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | False | 70.111 | 56.889 | 0.426 | 0.621 | 0.769 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | False | 68.803 | 56.904 | 0.386 | 0.563 | 0.857 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.262 | 0.4661 | -0.9796 | 5.364 | -4.053 | 8.048 |
| vx_err_rms | 54 | 0.8475 | 0.601 | 0.02928 | 2.577 | 0.02478 | 5.414 |
| pitch_abs_max | 54 | 0.2639 | 0.2067 | 0.02243 | 0.6895 | 0.01709 | 1.211 |
| saturated_frac_worst_joint | 54 | 0.228 | 0 | 0 | 0.9946 | 0 | 0.9995 |
| energy_J | 54 | 2212 | 798.9 | 95.29 | 8619 | 80.74 | 1.192e+04 |
| action_score_mean_0_100 | 54 | 72.53 | 72.61 | 45.38 | 93.22 | 43.82 | 93.69 |
| action_score_p10_0_100 | 54 | 62.12 | 60.53 | 34.77 | 88.76 | 32.49 | 89.98 |
| mean_vx_body_mps | 54 | 1.264 | 0.4666 | -0.9819 | 5.371 | -4.059 | 8.064 |
| max_sustained_forward_2s_mps | 54 | 1.537 | 0.1231 | 0 | 6.129 | 0 | 10.28 |
| cot_abs | 22 | 0.8329 | 0.6354 | 0.2333 | 1.572 | 0.2213 | 3.545 |
| cot_positive | 22 | 0.6866 | 0.5173 | 0.06878 | 1.41 | 0.0531 | 3.122 |
| cot_signed | 22 | 0.5402 | 0.3965 | -0.1255 | 1.247 | -0.1765 | 2.699 |
| time_to_80pct_command_s | 21 | 0.759 | 0.614 | 0.1745 | 1.701 | 0.124 | 2.25 |
| max_command_overspeed_mps | 54 | 0.4782 | 0 | 0 | 1.283 | 0 | 5.786 |
