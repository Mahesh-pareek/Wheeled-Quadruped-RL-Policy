# Backtest: 20261130T191321Z

- Mode: **nominal**
- Started: 2026-11-30T19:13:21+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 16 / 54 completed (29.6%; 95% CI 19.1%–42.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 6/54 attempted (execution errors count as failures)
- Instrumented safety passes: 36/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 22884; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 73.965/100.
- Grades: GOOD 8263, WATCH 10382, POOR 4239.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 60.909 | 0.500 |
| Body stability | 87.489 | 0.250 |
| Action smoothness | 68.581 | 0.100 |
| Actuator headroom | 98.534 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 11.1% | 1.488 m/s | 0.779 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 21 |
| insufficient_progress | 14 |
| push_recovery_not_settled | 8 |
| safety:self_collision | 2 |
| safety:tilt_over_70_deg | 16 |
| tracking_tolerance_exceeded | 36 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |
| tilt_over_70_deg | 16 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | True | 76.941 | 73.783 | 0.740 | 0.961 | 0.336 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | False | 64.448 | 58.090 | 1.073 | 1.429 | 1.181 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 69.568 | 66.308 | 1.082 | 1.478 | 0.600 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 59.433 | 52.433 | 1.497 | 2.056 | 1.833 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | False | False | 61.290 | 55.817 | n/a | n/a | 1.036 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | False | False | 57.035 | 48.994 | n/a | n/a | 2.604 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 79.091 | 75.410 | 0.015 | 0.244 | 0.361 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | True | 77.040 | 68.904 | 0.168 | 0.309 | 0.606 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 74.876 | 71.578 | -0.063 | 0.250 | 0.452 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | True | 71.114 | 62.041 | 0.078 | 0.282 | 0.695 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | True | False | 68.819 | 65.050 | -0.124 | 0.280 | 0.601 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | True | 64.825 | 57.726 | -0.003 | 0.263 | 1.013 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | False | False | 48.152 | 35.605 | n/a | n/a | 0.952 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | False | False | 43.954 | 33.022 | n/a | n/a | 1.453 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | False | 69.955 | 65.703 | 1.059 | 1.449 | 0.621 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | False | 69.528 | 66.203 | 1.230 | 1.609 | 0.668 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | False | 92.780 | 89.672 | n/a | n/a | 0.040 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | False | 90.835 | 82.130 | n/a | n/a | 0.055 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | False | False | 85.532 | 44.032 | n/a | n/a | 0.093 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | False | 92.033 | 86.153 | n/a | n/a | 0.037 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | False | 92.832 | 88.460 | n/a | n/a | 0.041 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | False | 92.388 | 88.121 | n/a | n/a | 0.033 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | False | False | 84.886 | 47.727 | n/a | n/a | 0.082 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | False | 92.658 | 88.025 | n/a | n/a | 0.031 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | False | 93.210 | 88.950 | n/a | n/a | 0.035 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | False | 92.988 | 86.958 | n/a | n/a | 0.026 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | False | False | 84.745 | 50.692 | n/a | n/a | 0.084 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | False | 78.014 | 62.265 | 0.465 | 0.690 | 0.550 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | False | 76.615 | 63.866 | 0.416 | 0.603 | 0.571 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | False | 73.928 | 61.042 | 0.381 | 0.529 | 0.646 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 78.157 | 61.789 | n/a | n/a | 0.262 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | False | False | 48.409 | 45.093 | n/a | n/a | 2.221 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | True | False | 58.889 | 53.079 | -0.173 | 0.335 | 0.979 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 59.598 | 54.799 | n/a | n/a | 1.209 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | False | False | 50.023 | 44.772 | n/a | n/a | 2.242 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | False | False | 42.048 | 38.820 | n/a | n/a | 4.765 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | False | False | 53.412 | 38.626 | n/a | n/a | 2.742 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | False | False | 49.767 | 34.883 | n/a | n/a | 3.491 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | False | False | 42.502 | 32.693 | n/a | n/a | 1.448 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | False | False | 45.335 | 32.178 | n/a | n/a | 1.233 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | False | 93.605 | 87.395 | n/a | n/a | 0.024 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | False | 93.564 | 89.823 | n/a | n/a | 0.024 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | False | False | 87.255 | 59.953 | n/a | n/a | 0.110 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 60.302 | 51.001 | 0.418 | 0.907 | 1.396 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | False | False | 86.939 | 45.521 | n/a | n/a | 0.089 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 62.798 | 52.875 | 0.368 | 0.787 | 1.327 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | False | False | 85.606 | 42.573 | n/a | n/a | 0.101 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | False | 65.759 | 56.417 | 0.332 | 0.701 | 1.253 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 89.026 | 77.641 | n/a | n/a | 0.164 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | False | 89.871 | 84.969 | n/a | n/a | 0.060 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | False | False | 46.290 | 35.456 | n/a | n/a | 1.657 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 59.444 | 51.123 | n/a | n/a | 0.601 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | False | 68.324 | 58.669 | 0.429 | 0.631 | 0.778 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | False | 68.588 | 54.568 | 0.384 | 0.575 | 0.865 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.183 | 0.4093 | -1.154 | 5.153 | -3.494 | 6.877 |
| vx_err_rms | 54 | 0.8589 | 0.6036 | 0.02956 | 2.652 | 0.02357 | 4.765 |
| pitch_abs_max | 54 | 0.283 | 0.1989 | 0.02126 | 0.7173 | 0.0174 | 1.203 |
| saturated_frac_worst_joint | 54 | 0.2291 | 0.001485 | 0 | 0.9821 | 0 | 0.999 |
| energy_J | 54 | 2183 | 855.1 | 101.2 | 8747 | 87.21 | 1.186e+04 |
| action_score_mean_0_100 | 54 | 71.57 | 70.53 | 44.85 | 93.07 | 42.05 | 93.61 |
| action_score_p10_0_100 | 54 | 60.55 | 58.38 | 34.23 | 88.63 | 32.18 | 89.82 |
| mean_vx_body_mps | 54 | 1.185 | 0.4097 | -1.158 | 5.161 | -3.497 | 6.892 |
| max_sustained_forward_2s_mps | 54 | 1.488 | 0.09549 | 0 | 6.112 | 0 | 9.043 |
| cot_abs | 21 | 0.7794 | 0.6308 | 0.25 | 1.609 | 0.2445 | 2.056 |
| cot_positive | 21 | 0.6224 | 0.5162 | 0.08084 | 1.419 | 0.07831 | 1.776 |
| cot_signed | 21 | 0.4654 | 0.384 | -0.1237 | 1.23 | -0.173 | 1.497 |
| time_to_80pct_command_s | 20 | 1.019 | 0.6332 | 0.1456 | 1.728 | 0.1185 | 8.161 |
| max_command_overspeed_mps | 54 | 0.4768 | 0 | 0 | 1.554 | 0 | 5.257 |
