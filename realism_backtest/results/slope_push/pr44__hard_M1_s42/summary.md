# Backtest: 20261130T191342Z

- Mode: **nominal**
- Started: 2026-11-30T19:13:42+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 54 completed (0.0%; 95% CI 0.0%–6.6%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 21/54 attempted (execution errors count as failures)
- Instrumented safety passes: 54/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 29446; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 74.877/100.
- Grades: GOOD 13258, WATCH 8966, POOR 7222.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 61.030 | 0.500 |
| Body stability | 87.949 | 0.250 |
| Action smoothness | 75.147 | 0.100 |
| Actuator headroom | 99.068 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 38.9% | 1.648 m/s | 0.575 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 10 |
| insufficient_progress | 8 |
| push_recovery_not_settled | 2 |
| tracking_tolerance_exceeded | 29 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | True | 86.369 | 80.566 | 0.654 | 0.694 | 0.213 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | False | 60.204 | 54.276 | 0.612 | 1.105 | 0.775 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 77.846 | 75.153 | 0.865 | 0.927 | 0.460 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 59.623 | 53.106 | 0.831 | 1.403 | 1.329 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 60.407 | 44.651 | n/a | n/a | 1.448 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | True | False | 58.023 | 44.853 | n/a | n/a | 3.701 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 79.597 | 78.739 | 0.003 | 0.058 | 0.380 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | True | 86.131 | 84.347 | 0.110 | 0.121 | 0.545 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 75.915 | 75.166 | -0.081 | 0.111 | 0.482 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | True | 84.753 | 75.778 | 0.018 | 0.083 | 0.551 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | True | False | 71.567 | 70.390 | -0.153 | 0.177 | 0.605 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | True | 75.194 | 68.169 | -0.063 | 0.121 | 0.599 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | True | False | 48.101 | 45.226 | 0.185 | 0.647 | 0.536 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | True | False | 40.816 | 38.017 | 0.119 | 0.918 | 0.767 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | False | 75.014 | 60.678 | 0.775 | 0.919 | 0.378 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | False | 75.523 | 56.514 | 0.744 | 0.971 | 0.310 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | True | 97.637 | 97.088 | n/a | n/a | 0.010 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | True | 95.865 | 94.489 | n/a | n/a | 0.022 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | True | False | 94.536 | 89.412 | n/a | n/a | 0.064 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | True | 96.402 | 94.914 | n/a | n/a | 0.018 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | True | 97.621 | 96.783 | n/a | n/a | 0.011 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | True | 96.316 | 94.645 | n/a | n/a | 0.016 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | True | False | 94.594 | 88.122 | n/a | n/a | 0.041 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | True | 96.768 | 94.359 | n/a | n/a | 0.013 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | True | 97.553 | 96.962 | n/a | n/a | 0.010 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | True | 96.666 | 92.930 | n/a | n/a | 0.011 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | True | False | 94.198 | 84.615 | n/a | n/a | 0.045 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | False | 86.448 | 72.255 | 0.414 | 0.456 | 0.641 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | True | 89.589 | 75.667 | 0.384 | 0.404 | 0.622 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | True | 90.284 | 75.243 | 0.349 | 0.371 | 0.608 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 87.648 | 78.565 | n/a | n/a | 0.110 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | True | False | 50.602 | 37.847 | n/a | n/a | 2.243 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | True | False | 64.276 | 62.597 | -0.201 | 0.226 | 0.852 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 59.421 | 47.345 | n/a | n/a | 1.450 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | True | False | 60.049 | 44.505 | n/a | n/a | 1.474 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 42.512 | 37.390 | n/a | n/a | 5.659 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | True | False | 49.713 | 34.438 | -0.044 | 0.266 | 4.101 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | True | False | 43.927 | 29.572 | -0.006 | 0.500 | 5.390 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | True | False | 37.296 | 34.553 | 0.120 | 1.185 | 0.750 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | True | False | 42.622 | 39.797 | 0.088 | 0.712 | 0.502 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | True | 96.048 | 91.101 | n/a | n/a | 0.017 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | True | 96.044 | 91.582 | n/a | n/a | 0.014 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | True | False | 92.249 | 81.403 | n/a | n/a | 0.178 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 62.637 | 48.547 | 0.387 | 0.738 | 1.514 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | True | False | 93.646 | 84.923 | n/a | n/a | 0.074 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 63.636 | 50.000 | 0.347 | 0.661 | 1.487 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | True | False | 91.853 | 83.978 | n/a | n/a | 0.071 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | False | 65.381 | 47.415 | 0.333 | 0.625 | 1.537 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 95.624 | 87.879 | n/a | n/a | 0.098 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | True | 96.398 | 94.644 | n/a | n/a | 0.011 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | True | False | 61.383 | 52.989 | n/a | n/a | 0.555 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 78.478 | 71.551 | n/a | n/a | 0.216 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | True | 67.388 | 48.625 | 0.385 | 0.581 | 0.810 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | True | 66.396 | 48.108 | 0.346 | 0.532 | 0.784 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.246 | 0.3891 | -0.557 | 4.374 | -4.247 | 9.135 |
| vx_err_rms | 54 | 0.8353 | 0.5189 | 0.01103 | 3.841 | 0.009576 | 5.659 |
| pitch_abs_max | 54 | 0.2654 | 0.2212 | 0.04096 | 0.5826 | 0.0231 | 0.7682 |
| saturated_frac_worst_joint | 54 | 0.08619 | 0.003125 | 0 | 0.479 | 0 | 0.538 |
| energy_J | 54 | 2297 | 932.2 | 40.67 | 7932 | 26.14 | 1.277e+04 |
| action_score_mean_0_100 | 54 | 76.01 | 78.16 | 42.58 | 97.04 | 37.3 | 97.64 |
| action_score_p10_0_100 | 54 | 68.19 | 73.7 | 36.4 | 95.57 | 29.57 | 97.09 |
| mean_vx_body_mps | 54 | 1.247 | 0.3895 | -0.5574 | 4.38 | -4.254 | 9.146 |
| max_sustained_forward_2s_mps | 54 | 1.648 | 0.5674 | 0 | 5.35 | 0 | 11.68 |
| cot_abs | 27 | 0.5747 | 0.581 | 0.09167 | 1.161 | 0.05843 | 1.403 |
| cot_positive | 27 | 0.4266 | 0.4353 | 0.0135 | 0.8849 | 0.01192 | 1.117 |
| cot_signed | 27 | 0.2786 | 0.3328 | -0.1315 | 0.8143 | -0.2006 | 0.865 |
| time_to_80pct_command_s | 26 | 1.349 | 0.99 | 0.2773 | 2.691 | 0.1825 | 6.956 |
| max_command_overspeed_mps | 54 | 0.4441 | 0 | 0 | 1.133 | 0 | 7.248 |
