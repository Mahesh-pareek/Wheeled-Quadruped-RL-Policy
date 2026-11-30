# Backtest: 20261130T191221Z

- Mode: **nominal**
- Started: 2026-11-30T19:12:21+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 1 / 54 completed (1.9%; 95% CI 0.3%–9.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 16/54 attempted (execution errors count as failures)
- Instrumented safety passes: 52/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 29090; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 72.622/100.
- Grades: GOOD 12277, WATCH 8196, POOR 8617.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 57.511 | 0.500 |
| Body stability | 87.467 | 0.250 |
| Action smoothness | 72.010 | 0.100 |
| Actuator headroom | 98.654 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 29.6% | 1.971 m/s | 0.838 |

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
| safety:self_collision | 1 |
| safety:tilt_over_70_deg | 1 |
| tracking_tolerance_exceeded | 33 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |
| tilt_over_70_deg | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | True | 84.651 | 80.742 | 0.665 | 0.709 | 0.272 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | True | 80.974 | 73.674 | 0.838 | 0.921 | 0.949 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 67.541 | 66.301 | 1.362 | 1.706 | 0.831 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 74.804 | 66.574 | 1.025 | 1.123 | 1.281 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 64.384 | 64.246 | 1.110 | 1.817 | 0.944 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | True | False | 65.168 | 63.343 | 1.341 | 1.498 | 2.008 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 84.734 | 83.314 | 0.002 | 0.080 | 0.171 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | False | 55.410 | 46.224 | 0.166 | 0.482 | 1.634 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | False | 76.357 | 64.705 | -0.055 | 0.192 | 0.338 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | False | 47.127 | 39.460 | 0.086 | 0.462 | 2.392 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | True | False | 61.556 | 43.834 | -0.100 | 0.350 | 0.938 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | False | 40.367 | 33.773 | -0.001 | 0.502 | 3.719 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | True | False | 50.881 | 46.983 | 0.147 | 0.657 | 1.147 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | True | False | 41.636 | 37.797 | 0.172 | 0.879 | 1.386 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | False | 75.320 | 68.385 | 0.804 | 0.978 | 0.445 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | False | 73.032 | 65.919 | 0.767 | 1.136 | 0.363 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | True | 97.141 | 95.337 | n/a | n/a | 0.018 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | False | 95.694 | 89.989 | n/a | n/a | 0.036 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | True | False | 93.683 | 83.723 | n/a | n/a | 0.078 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | True | 95.969 | 90.522 | n/a | n/a | 0.036 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | True | 97.475 | 94.110 | n/a | n/a | 0.020 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | True | 96.495 | 92.269 | n/a | n/a | 0.025 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | True | False | 93.480 | 84.004 | n/a | n/a | 0.063 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | True | 96.754 | 93.172 | n/a | n/a | 0.020 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | True | 97.634 | 94.175 | n/a | n/a | 0.017 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | True | 96.761 | 92.916 | n/a | n/a | 0.019 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | True | False | 94.442 | 82.077 | n/a | n/a | 0.044 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | True | 73.957 | 65.876 | 0.482 | 0.553 | 0.523 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | True | 69.107 | 53.085 | 0.413 | 0.603 | 0.691 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | True | 65.302 | 53.680 | 0.368 | 0.599 | 0.776 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 89.636 | 84.231 | n/a | n/a | 0.090 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | True | False | 61.935 | 62.357 | n/a | n/a | 1.045 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | True | False | 44.244 | 39.079 | -0.174 | 0.401 | 2.440 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 63.539 | 63.528 | 1.201 | 2.835 | 0.978 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | True | False | 63.049 | 63.057 | n/a | n/a | 0.998 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 45.608 | 43.936 | n/a | n/a | 5.409 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | False | False | 40.017 | 32.307 | n/a | n/a | 5.667 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | False | False | 40.618 | 30.315 | n/a | n/a | 4.419 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | True | False | 37.481 | 34.173 | 0.091 | 0.908 | 1.870 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | True | False | 48.679 | 45.713 | 0.006 | 0.499 | 1.213 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | True | 96.775 | 92.385 | n/a | n/a | 0.020 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | True | 96.788 | 91.386 | n/a | n/a | 0.017 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | True | False | 91.677 | 68.984 | n/a | n/a | 0.187 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 57.147 | 44.781 | 0.440 | 0.836 | 1.295 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | True | False | 92.523 | 75.262 | n/a | n/a | 0.091 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 55.943 | 42.815 | 0.372 | 0.727 | 1.285 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | True | False | 93.185 | 81.041 | n/a | n/a | 0.081 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | False | 57.883 | 45.110 | 0.359 | 0.653 | 1.462 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 94.802 | 86.738 | n/a | n/a | 0.122 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | True | 95.824 | 92.047 | n/a | n/a | 0.030 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | True | False | 86.133 | 57.614 | n/a | n/a | 0.256 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 82.103 | 71.263 | n/a | n/a | 0.194 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | False | 59.744 | 48.091 | 0.409 | 0.699 | 0.762 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | False | 60.778 | 48.189 | 0.367 | 0.651 | 0.788 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.589 | 0.3979 | -0.008714 | 5.641 | -4.058 | 8.596 |
| vx_err_rms | 54 | 0.9612 | 0.6068 | 0.01848 | 3.964 | 0.01652 | 5.667 |
| pitch_abs_max | 54 | 0.2773 | 0.243 | 0.01759 | 0.6312 | 0.01104 | 1.176 |
| saturated_frac_worst_joint | 54 | 0.295 | 0.007542 | 0 | 0.9904 | 0 | 0.9942 |
| energy_J | 54 | 2815 | 565 | 40.52 | 8319 | 29.19 | 9148 |
| action_score_mean_0_100 | 54 | 73.41 | 74.38 | 40.53 | 96.91 | 37.48 | 97.63 |
| action_score_p10_0_100 | 54 | 65.83 | 65.9 | 34.03 | 93.5 | 30.32 | 95.34 |
| mean_vx_body_mps | 54 | 1.59 | 0.3983 | -0.008707 | 5.646 | -4.064 | 8.609 |
| max_sustained_forward_2s_mps | 54 | 1.971 | 0.5234 | 0.01565 | 6.276 | 0 | 10.86 |
| cot_abs | 28 | 0.8377 | 0.6783 | 0.2474 | 1.778 | 0.08028 | 2.835 |
| cot_positive | 28 | 0.645 | 0.5133 | 0.08437 | 1.509 | 0.04106 | 2.018 |
| cot_signed | 28 | 0.4523 | 0.37 | -0.08437 | 1.292 | -0.174 | 1.362 |
| time_to_80pct_command_s | 25 | 1.014 | 0.596 | 0.1426 | 2.468 | 0.11 | 3.291 |
| max_command_overspeed_mps | 54 | 0.8328 | 0 | 0 | 3.983 | 0 | 9.003 |
