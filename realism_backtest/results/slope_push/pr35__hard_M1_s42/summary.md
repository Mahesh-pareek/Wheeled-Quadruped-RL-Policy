# Backtest: 20261130T191241Z

- Mode: **nominal**
- Started: 2026-11-30T19:12:41+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 2 / 54 completed (3.7%; 95% CI 1.0%–12.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 13/54 attempted (execution errors count as failures)
- Instrumented safety passes: 51/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 28190; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 74.144/100.
- Grades: GOOD 11751, WATCH 9421, POOR 7018.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 60.328 | 0.500 |
| Body stability | 89.408 | 0.250 |
| Action smoothness | 67.732 | 0.100 |
| Actuator headroom | 99.031 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 24.1% | 1.784 m/s | 0.899 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 11 |
| insufficient_progress | 11 |
| safety:self_collision | 1 |
| safety:tilt_over_70_deg | 2 |
| tracking_tolerance_exceeded | 36 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |
| tilt_over_70_deg | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | False | 79.431 | 78.865 | 0.645 | 0.703 | 0.395 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | False | 67.216 | 62.857 | 0.694 | 1.130 | 1.435 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 73.678 | 73.022 | 0.970 | 1.100 | 0.623 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 66.154 | 64.953 | 0.869 | 0.950 | 2.307 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 64.567 | 58.336 | n/a | n/a | 1.065 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | True | False | 65.489 | 64.438 | 1.217 | 1.364 | 2.610 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 90.097 | 89.296 | -0.018 | 0.134 | 0.145 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | False | 63.234 | 57.259 | 0.035 | 0.433 | 1.370 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 64.728 | 56.218 | -0.067 | 0.284 | 0.464 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | False | 58.569 | 52.238 | -0.016 | 0.436 | 1.869 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | False | False | 63.418 | 50.622 | n/a | n/a | 0.566 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | False | 51.617 | 45.038 | -0.072 | 0.449 | 2.701 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | True | False | 46.363 | 41.374 | 0.215 | 0.746 | 1.276 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | True | False | 39.674 | 35.564 | 0.196 | 0.912 | 1.388 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | False | 69.064 | 64.976 | 0.833 | 1.225 | 0.304 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | True | 71.914 | 64.775 | 0.757 | 1.090 | 0.287 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | True | 96.823 | 93.876 | n/a | n/a | 0.026 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | False | 94.410 | 84.104 | n/a | n/a | 0.052 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | True | False | 94.062 | 85.063 | n/a | n/a | 0.067 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | True | 95.815 | 90.107 | n/a | n/a | 0.033 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | True | 97.044 | 93.197 | n/a | n/a | 0.029 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | True | 96.154 | 91.778 | n/a | n/a | 0.034 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | True | False | 92.783 | 80.846 | n/a | n/a | 0.048 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | True | 96.271 | 91.121 | n/a | n/a | 0.030 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | True | 97.426 | 93.023 | n/a | n/a | 0.026 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | True | 96.314 | 91.345 | n/a | n/a | 0.030 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | True | False | 93.478 | 79.142 | n/a | n/a | 0.052 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | False | 73.444 | 60.620 | 0.225 | 0.574 | 0.590 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | False | 74.912 | 62.755 | 0.220 | 0.507 | 0.571 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | False | 78.330 | 63.048 | 0.214 | 0.459 | 0.563 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 93.123 | 80.377 | n/a | n/a | 0.095 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | True | False | 49.593 | 49.162 | n/a | n/a | 2.253 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | False | False | 59.860 | 47.327 | n/a | n/a | 0.343 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 63.819 | 58.589 | 2.301 | 4.419 | 0.864 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | True | False | 66.087 | 61.183 | 1.288 | 2.564 | 0.681 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 41.900 | 38.182 | n/a | n/a | 5.931 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | True | False | 44.718 | 35.711 | -0.060 | 0.313 | 6.472 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | True | False | 43.349 | 32.391 | -0.054 | 0.600 | 4.879 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | False | False | 37.494 | 32.578 | n/a | n/a | 1.124 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | True | False | 43.235 | 38.701 | 0.125 | 0.734 | 0.913 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | True | 96.458 | 91.713 | n/a | n/a | 0.029 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | True | 96.341 | 90.440 | n/a | n/a | 0.030 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | True | False | 91.489 | 78.321 | n/a | n/a | 0.128 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 66.000 | 44.663 | 0.253 | 0.801 | 1.287 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | True | False | 92.383 | 78.615 | n/a | n/a | 0.070 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 68.588 | 51.335 | 0.232 | 0.684 | 1.247 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | True | False | 92.878 | 79.694 | n/a | n/a | 0.053 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | False | 70.475 | 55.472 | 0.218 | 0.614 | 1.256 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 94.333 | 82.135 | n/a | n/a | 0.132 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | True | 95.248 | 88.209 | n/a | n/a | 0.040 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | True | False | 80.462 | 52.508 | n/a | n/a | 0.348 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 83.234 | 74.777 | n/a | n/a | 0.139 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | False | 72.285 | 55.412 | 0.215 | 0.555 | 0.683 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | False | 73.089 | 59.154 | 0.208 | 0.497 | 0.706 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.396 | 0.3942 | -0.1074 | 4.869 | -4.5 | 9.01 |
| vx_err_rms | 54 | 0.9381 | 0.5134 | 0.02869 | 3.463 | 0.02604 | 6.472 |
| pitch_abs_max | 54 | 0.2614 | 0.1937 | 0.01741 | 0.69 | 0.01311 | 1.14 |
| saturated_frac_worst_joint | 54 | 0.0621 | 0.002 | 0 | 0.3149 | 0 | 0.4275 |
| energy_J | 54 | 2694 | 907.6 | 43.7 | 8265 | 35.16 | 1.495e+04 |
| action_score_mean_0_100 | 54 | 74.61 | 73.27 | 42.77 | 96.59 | 37.49 | 97.43 |
| action_score_p10_0_100 | 54 | 66.23 | 63.74 | 35.66 | 92.21 | 32.39 | 93.88 |
| mean_vx_body_mps | 54 | 1.397 | 0.3946 | -0.1074 | 4.873 | -4.507 | 9.02 |
| max_sustained_forward_2s_mps | 54 | 1.784 | 0.5203 | 0 | 5.519 | 0 | 12.4 |
| cot_abs | 27 | 0.8992 | 0.684 | 0.2924 | 2.204 | 0.1344 | 4.419 |
| cot_positive | 27 | 0.6652 | 0.4293 | 0.1138 | 1.735 | 0.0584 | 3.36 |
| cot_signed | 27 | 0.4312 | 0.2182 | -0.06488 | 1.267 | -0.07215 | 2.301 |
| time_to_80pct_command_s | 23 | 0.9926 | 0.813 | 0.1821 | 1.804 | 0.157 | 3.866 |
| max_command_overspeed_mps | 54 | 0.6441 | 0 | 0 | 2.635 | 0 | 10.23 |
