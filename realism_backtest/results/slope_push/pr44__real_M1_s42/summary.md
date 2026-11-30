# Backtest: 20261130T191321Z

- Mode: **nominal**
- Started: 2026-11-30T19:13:22+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 1 / 54 completed (1.9%; 95% CI 0.3%–9.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 22/54 attempted (execution errors count as failures)
- Instrumented safety passes: 53/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 29189; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 75.647/100.
- Grades: GOOD 13567, WATCH 8597, POOR 7025.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 61.812 | 0.500 |
| Body stability | 88.581 | 0.250 |
| Action smoothness | 77.328 | 0.100 |
| Actuator headroom | 99.086 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 40.7% | 1.587 m/s | 0.574 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 11 |
| insufficient_progress | 8 |
| push_recovery_not_settled | 2 |
| safety:tilt_over_70_deg | 1 |
| tracking_tolerance_exceeded | 27 |

| Safety failure reason | Cases |
|---|---:|
| tilt_over_70_deg | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | True | 86.541 | 83.211 | 0.654 | 0.689 | 0.210 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | False | 60.588 | 56.117 | 0.665 | 1.160 | 0.833 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 77.901 | 75.862 | 0.860 | 0.916 | 0.465 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 60.219 | 54.726 | 0.929 | 1.479 | 1.526 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 57.406 | 42.008 | n/a | n/a | 1.674 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | True | False | 59.643 | 49.714 | n/a | n/a | 3.488 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 79.651 | 78.902 | 0.002 | 0.056 | 0.381 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | True | 86.115 | 84.245 | 0.109 | 0.120 | 0.558 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 76.030 | 75.208 | -0.081 | 0.110 | 0.477 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | True | 82.247 | 71.108 | 0.016 | 0.088 | 0.613 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | True | False | 71.280 | 70.467 | -0.153 | 0.176 | 0.618 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | False | 72.952 | 46.201 | -0.045 | 0.204 | 0.634 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | True | False | 49.638 | 46.467 | 0.253 | 0.632 | 0.413 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | True | False | 41.798 | 39.215 | 0.200 | 0.918 | 0.538 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | True | 76.800 | 66.810 | 0.764 | 0.867 | 0.361 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | False | 76.255 | 58.897 | 0.745 | 0.923 | 0.298 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | True | 97.654 | 96.773 | n/a | n/a | 0.009 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | True | 96.119 | 94.433 | n/a | n/a | 0.019 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | True | False | 94.827 | 91.343 | n/a | n/a | 0.059 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | True | 96.369 | 94.280 | n/a | n/a | 0.016 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | True | 97.652 | 96.499 | n/a | n/a | 0.009 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | True | 96.489 | 95.852 | n/a | n/a | 0.015 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | True | False | 94.650 | 84.879 | n/a | n/a | 0.046 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | True | 96.788 | 95.551 | n/a | n/a | 0.011 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | True | 97.413 | 96.230 | n/a | n/a | 0.010 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | True | 96.541 | 92.965 | n/a | n/a | 0.010 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | True | False | 94.260 | 81.819 | n/a | n/a | 0.050 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | True | 89.178 | 71.564 | 0.428 | 0.458 | 0.649 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | True | 91.368 | 75.265 | 0.389 | 0.404 | 0.629 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | True | 92.672 | 80.103 | 0.354 | 0.368 | 0.615 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 87.597 | 79.015 | n/a | n/a | 0.109 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | True | False | 51.307 | 40.614 | n/a | n/a | 2.139 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | True | False | 63.880 | 62.258 | -0.193 | 0.231 | 0.862 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 57.163 | 42.336 | n/a | n/a | 1.697 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | True | False | 59.584 | 49.383 | n/a | n/a | 1.385 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 45.087 | 41.804 | n/a | n/a | 5.554 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | True | False | 56.713 | 37.888 | -0.033 | 0.121 | 4.247 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | False | False | 51.590 | 31.003 | n/a | n/a | 3.972 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | True | False | 37.662 | 34.814 | 0.140 | 1.089 | 0.674 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | True | False | 42.263 | 39.043 | 0.173 | 0.832 | 0.457 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | True | 95.659 | 90.974 | n/a | n/a | 0.021 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | False | 94.435 | 90.616 | n/a | n/a | 0.033 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | True | False | 92.483 | 79.104 | n/a | n/a | 0.155 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 65.334 | 48.215 | 0.394 | 0.726 | 1.511 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | True | False | 93.634 | 87.857 | n/a | n/a | 0.083 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 65.655 | 48.191 | 0.344 | 0.634 | 1.508 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | True | False | 92.950 | 82.271 | n/a | n/a | 0.070 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | True | 66.803 | 49.635 | 0.339 | 0.616 | 1.593 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 95.473 | 87.787 | n/a | n/a | 0.094 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | True | 96.407 | 95.281 | n/a | n/a | 0.014 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | True | False | 60.872 | 53.169 | n/a | n/a | 0.571 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 78.095 | 72.023 | n/a | n/a | 0.222 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | True | 69.004 | 49.284 | 0.384 | 0.567 | 0.817 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | True | 68.156 | 49.442 | 0.350 | 0.525 | 0.798 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.178 | 0.3895 | -0.5183 | 4.249 | -4.16 | 6.963 |
| vx_err_rms | 54 | 0.8115 | 0.4708 | 0.009951 | 3.658 | 0.00881 | 5.554 |
| pitch_abs_max | 54 | 0.2624 | 0.2076 | 0.04444 | 0.5432 | 0.02307 | 1.207 |
| saturated_frac_worst_joint | 54 | 0.08523 | 0.001167 | 0 | 0.4871 | 0 | 0.502 |
| energy_J | 54 | 2006 | 845.3 | 37.96 | 7218 | 24.4 | 7639 |
| action_score_mean_0_100 | 54 | 76.57 | 78 | 44.1 | 97.01 | 37.66 | 97.65 |
| action_score_p10_0_100 | 54 | 68.31 | 71.79 | 38.64 | 95.98 | 31 | 96.77 |
| mean_vx_body_mps | 54 | 1.179 | 0.3899 | -0.5186 | 4.254 | -4.167 | 6.973 |
| max_sustained_forward_2s_mps | 54 | 1.587 | 0.5328 | 0 | 5.151 | 0 | 10.33 |
| cot_abs | 26 | 0.5735 | 0.5917 | 0.09378 | 1.142 | 0.05634 | 1.479 |
| cot_positive | 26 | 0.4404 | 0.4594 | 0.01547 | 0.9062 | 0.01122 | 1.204 |
| cot_signed | 26 | 0.3073 | 0.3413 | -0.1352 | 0.836 | -0.1927 | 0.9293 |
| time_to_80pct_command_s | 25 | 1.152 | 1.019 | 0.2888 | 2.582 | 0.192 | 2.754 |
| max_command_overspeed_mps | 54 | 0.4139 | 0 | 0 | 1.114 | 0 | 7.535 |
