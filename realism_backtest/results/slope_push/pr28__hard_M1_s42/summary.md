# Backtest: 20261130T191321Z

- Mode: **nominal**
- Started: 2026-11-30T19:13:21+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 2 / 54 completed (3.7%; 95% CI 1.0%–12.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 19/54 attempted (execution errors count as failures)
- Instrumented safety passes: 51/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 28363; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 72.984/100.
- Grades: GOOD 11129, WATCH 8840, POOR 8394.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 58.691 | 0.500 |
| Body stability | 86.914 | 0.250 |
| Action smoothness | 70.355 | 0.100 |
| Actuator headroom | 99.162 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 35.2% | 1.939 m/s | 0.925 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 11 |
| insufficient_progress | 9 |
| safety:self_collision | 1 |
| safety:tilt_over_70_deg | 2 |
| tracking_tolerance_exceeded | 30 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |
| tilt_over_70_deg | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | False | 79.474 | 79.079 | 0.653 | 0.710 | 0.392 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | True | 67.159 | 65.895 | 0.860 | 0.916 | 1.061 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 73.534 | 72.756 | 0.993 | 1.140 | 0.626 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 64.640 | 52.231 | 1.078 | 1.381 | 1.561 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 63.830 | 58.565 | n/a | n/a | 1.072 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | True | False | 62.534 | 51.955 | 1.669 | 2.291 | 1.994 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 90.216 | 89.312 | -0.018 | 0.133 | 0.133 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | False | 65.628 | 55.864 | 0.207 | 0.306 | 0.984 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 64.909 | 56.175 | -0.068 | 0.286 | 0.461 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | False | 51.236 | 44.136 | 0.116 | 0.426 | 2.026 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | False | False | 64.180 | 51.166 | n/a | n/a | 0.588 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | False | 44.981 | 38.040 | 0.002 | 0.454 | 3.861 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | True | False | 54.969 | 48.594 | 0.300 | 0.778 | 1.145 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | True | False | 45.796 | 40.540 | 0.183 | 0.726 | 1.790 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | False | 70.160 | 66.430 | 0.855 | 1.382 | 0.326 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | True | 72.656 | 67.278 | 0.749 | 1.128 | 0.285 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | True | 96.823 | 93.876 | n/a | n/a | 0.026 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | False | 94.410 | 84.104 | n/a | n/a | 0.052 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | True | False | 94.062 | 85.063 | n/a | n/a | 0.067 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | True | 95.815 | 90.107 | n/a | n/a | 0.033 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | True | 97.044 | 93.197 | n/a | n/a | 0.029 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | True | 96.154 | 91.778 | n/a | n/a | 0.034 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | True | False | 92.253 | 78.094 | n/a | n/a | 0.059 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | True | 96.271 | 91.121 | n/a | n/a | 0.030 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | True | 97.426 | 93.023 | n/a | n/a | 0.026 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | True | 96.314 | 91.345 | n/a | n/a | 0.030 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | True | False | 93.333 | 80.406 | n/a | n/a | 0.050 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | False | 67.806 | 55.011 | 0.479 | 0.679 | 0.690 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | True | 68.872 | 54.924 | 0.422 | 0.619 | 0.631 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | True | 68.493 | 51.915 | 0.377 | 0.589 | 0.631 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 93.123 | 80.377 | n/a | n/a | 0.095 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | True | False | 49.507 | 48.877 | n/a | n/a | 2.267 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | False | False | 55.439 | 46.046 | n/a | n/a | 0.312 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 65.039 | 59.157 | 1.881 | 3.457 | 0.827 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | True | False | 66.025 | 62.024 | 1.290 | 2.592 | 0.678 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 41.793 | 38.179 | n/a | n/a | 5.941 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | True | False | 40.444 | 32.575 | -0.004 | 0.336 | 6.840 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | False | False | 46.224 | 34.800 | n/a | n/a | 3.485 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | True | False | 36.037 | 32.028 | 0.105 | 0.781 | 2.948 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | True | False | 55.505 | 44.538 | 0.088 | 0.406 | 1.405 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | True | 96.458 | 91.713 | n/a | n/a | 0.029 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | True | 96.341 | 90.440 | n/a | n/a | 0.030 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | True | False | 91.218 | 66.760 | n/a | n/a | 0.146 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 59.263 | 45.401 | 0.424 | 0.777 | 1.217 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | True | False | 91.957 | 74.904 | n/a | n/a | 0.079 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 60.158 | 46.720 | 0.374 | 0.677 | 1.302 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | True | False | 92.661 | 80.129 | n/a | n/a | 0.061 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | True | 59.941 | 45.322 | 0.366 | 0.656 | 1.633 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 94.333 | 82.135 | n/a | n/a | 0.132 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | True | 95.248 | 88.209 | n/a | n/a | 0.040 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | True | False | 80.693 | 52.713 | n/a | n/a | 0.341 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 83.234 | 74.777 | n/a | n/a | 0.139 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | True | 62.675 | 48.511 | 0.419 | 0.703 | 0.688 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | True | 64.382 | 47.741 | 0.371 | 0.642 | 0.686 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.478 | 0.5047 | -0.1092 | 5.44 | -4.51 | 9.012 |
| vx_err_rms | 54 | 0.9632 | 0.5243 | 0.02869 | 3.617 | 0.02604 | 6.84 |
| pitch_abs_max | 54 | 0.3325 | 0.3002 | 0.01741 | 0.854 | 0.01311 | 1.104 |
| saturated_frac_worst_joint | 54 | 0.1752 | 0.005 | 0 | 0.5224 | 0 | 0.5463 |
| energy_J | 54 | 2850 | 1026 | 43.7 | 8131 | 35.16 | 9776 |
| action_score_mean_0_100 | 54 | 73.49 | 68.68 | 43.86 | 96.59 | 36.04 | 97.43 |
| action_score_p10_0_100 | 54 | 64.56 | 60.59 | 36.91 | 92.21 | 32.03 | 93.88 |
| mean_vx_body_mps | 54 | 1.48 | 0.5052 | -0.1091 | 5.445 | -4.517 | 9.024 |
| max_sustained_forward_2s_mps | 54 | 1.939 | 0.6042 | 0 | 6.542 | 0 | 13.14 |
| cot_abs | 27 | 0.9249 | 0.7031 | 0.2916 | 2.502 | 0.1326 | 3.457 |
| cot_positive | 27 | 0.7248 | 0.5255 | 0.1259 | 1.968 | 0.05736 | 2.669 |
| cot_signed | 27 | 0.5248 | 0.3769 | -0.01372 | 1.555 | -0.06817 | 1.881 |
| time_to_80pct_command_s | 23 | 0.8358 | 0.61 | 0.1574 | 2.296 | 0.1115 | 3.552 |
| max_command_overspeed_mps | 54 | 0.7799 | 0 | 0 | 4.666 | 0 | 11.02 |
