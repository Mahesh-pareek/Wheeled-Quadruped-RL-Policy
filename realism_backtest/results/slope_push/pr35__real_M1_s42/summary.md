# Backtest: 20261130T191221Z

- Mode: **nominal**
- Started: 2026-11-30T19:12:22+00:00
- Cases: 54/54 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 2 / 54 completed (3.7%; 95% CI 1.0%–12.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 14/54 attempted (execution errors count as failures)
- Instrumented safety passes: 52/54
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 28556; unobserved final actions: 54; invalid-state rows: 0.
- Mean action outcome score: 74.417/100.
- Grades: GOOD 11739, WATCH 9519, POOR 7298.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 60.214 | 0.500 |
| Body stability | 89.906 | 0.250 |
| Action smoothness | 69.792 | 0.100 |
| Actuator headroom | 99.030 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 54 | 25.9% | 1.708 m/s | 0.746 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 11 |
| insufficient_progress | 12 |
| safety:tilt_over_70_deg | 2 |
| tracking_tolerance_exceeded | 32 |

| Safety failure reason | Cases |
|---|---:|
| tilt_over_70_deg | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_sp_slope_up_15_1mps_t001` | completed | 4092496445 | True | False | 79.705 | 79.375 | 0.646 | 0.698 | 0.390 |
| `0002_sp_slope_up_15_3mps_t001` | completed | 597981046 | True | False | 67.313 | 63.496 | 0.698 | 1.124 | 1.467 |
| `0003_sp_slope_up_20_1mps_t001` | completed | 2992791341 | True | False | 73.659 | 72.832 | 0.979 | 1.099 | 0.632 |
| `0004_sp_slope_up_20_3mps_t001` | completed | 8789344 | True | False | 67.005 | 65.738 | 0.849 | 0.921 | 2.356 |
| `0005_sp_slope_up_25_1mps_t001` | completed | 4276457654 | True | False | 64.426 | 58.013 | n/a | n/a | 1.094 |
| `0006_sp_slope_up_25_3mps_t001` | completed | 2506980064 | True | False | 65.626 | 65.292 | 1.229 | 1.364 | 2.615 |
| `0007_sp_slope_down_15_1mps_t001` | completed | 2762429227 | True | True | 90.531 | 89.746 | -0.019 | 0.125 | 0.138 |
| `0008_sp_slope_down_15_3mps_t001` | completed | 2919249064 | True | False | 64.833 | 58.420 | 0.046 | 0.394 | 1.293 |
| `0009_sp_slope_down_20_1mps_t001` | completed | 1440605608 | True | True | 64.199 | 53.107 | -0.068 | 0.260 | 0.400 |
| `0010_sp_slope_down_20_3mps_t001` | completed | 346741895 | True | False | 59.313 | 52.845 | -0.002 | 0.398 | 1.749 |
| `0011_sp_slope_down_25_1mps_t001` | completed | 462893409 | False | False | 61.391 | 50.837 | n/a | n/a | 0.655 |
| `0012_sp_slope_down_25_3mps_t001` | completed | 3361269228 | True | False | 52.963 | 46.442 | -0.058 | 0.407 | 2.534 |
| `0013_sp_cross_slope_15_2mps_t001` | completed | 2888650194 | True | False | 48.793 | 43.706 | 0.242 | 0.714 | 0.985 |
| `0014_sp_cross_slope_20_2mps_t001` | completed | 2913916211 | True | False | 40.910 | 35.899 | 0.236 | 0.926 | 1.019 |
| `0015_sp_slope_up_20_1mps_5kg_t001` | completed | 1222182101 | True | False | 76.580 | 74.055 | 0.753 | 0.861 | 0.413 |
| `0016_sp_slope_up_20_1mps_10kg_t001` | completed | 1480395186 | True | True | 76.166 | 70.997 | 0.703 | 0.851 | 0.306 |
| `0017_sp_push_stand_100n_0kg_t001` | completed | 54049713 | True | True | 96.907 | 94.643 | n/a | n/a | 0.024 |
| `0018_sp_push_stand_250n_0kg_t001` | completed | 3874529043 | True | False | 95.025 | 86.587 | n/a | n/a | 0.042 |
| `0019_sp_push_stand_400n_0kg_t001` | completed | 3458589955 | True | False | 93.488 | 84.781 | n/a | n/a | 0.062 |
| `0020_sp_push_stand_250n_2-5kg_t001` | completed | 3681775759 | True | True | 96.154 | 91.962 | n/a | n/a | 0.029 |
| `0021_sp_push_stand_100n_5kg_t001` | completed | 1754070208 | True | True | 97.083 | 93.670 | n/a | n/a | 0.026 |
| `0022_sp_push_stand_250n_5kg_t001` | completed | 2595413442 | True | True | 96.547 | 93.207 | n/a | n/a | 0.028 |
| `0023_sp_push_stand_400n_5kg_t001` | completed | 2107170796 | True | False | 92.769 | 80.280 | n/a | n/a | 0.057 |
| `0024_sp_push_stand_250n_7-5kg_t001` | completed | 800520768 | True | True | 96.533 | 92.883 | n/a | n/a | 0.025 |
| `0025_sp_push_stand_100n_10kg_t001` | completed | 2487915696 | True | True | 97.517 | 94.481 | n/a | n/a | 0.022 |
| `0026_sp_push_stand_250n_10kg_t001` | completed | 368876128 | True | True | 96.560 | 92.501 | n/a | n/a | 0.025 |
| `0027_sp_push_stand_400n_10kg_t001` | completed | 4277182409 | True | False | 94.496 | 82.513 | n/a | n/a | 0.037 |
| `0028_sp_push_moving_3mps_250n_0kg_t001` | completed | 3295850144 | True | False | 72.030 | 61.188 | 0.236 | 0.552 | 0.564 |
| `0029_sp_push_moving_3mps_250n_5kg_t001` | completed | 1992833856 | True | False | 75.849 | 63.884 | 0.227 | 0.482 | 0.554 |
| `0030_sp_push_moving_3mps_250n_10kg_t001` | completed | 3880010233 | True | True | 77.334 | 65.472 | 0.227 | 0.432 | 0.551 |
| `0031_sp_push_slope_up_15_stand_250n_5kg_t001` | completed | 992628965 | True | False | 93.449 | 81.726 | n/a | n/a | 0.089 |
| `0032_sh_slope_up_30_1mps_t001` | completed | 3731387879 | True | False | 49.680 | 49.309 | n/a | n/a | 2.255 |
| `0033_sh_slope_down_30_1mps_t001` | completed | 61297828 | False | False | 59.833 | 47.507 | n/a | n/a | 0.341 |
| `0034_sh_slope_up_25_1mps_5kg_t001` | completed | 3475565120 | True | False | 70.035 | 65.908 | 1.257 | 1.606 | 0.745 |
| `0035_sh_slope_up_25_1mps_10kg_t001` | completed | 2958324210 | True | False | 68.065 | 65.378 | 1.103 | 1.997 | 0.603 |
| `0036_sh_slope_up_25_1mps_lowgrip_t001` | completed | 3709043714 | True | False | 47.248 | 45.889 | n/a | n/a | 5.712 |
| `0037_sh_slope_down_25_3mps_lowgrip_t001` | completed | 2687503958 | True | False | 45.076 | 35.858 | -0.058 | 0.287 | 6.381 |
| `0038_sh_slope_down_25_5mps_t001` | completed | 1341635043 | True | False | 42.999 | 33.257 | -0.052 | 0.606 | 4.555 |
| `0039_sh_cross_slope_25_2mps_t001` | completed | 2964887815 | True | False | 37.126 | 33.259 | 0.165 | 1.064 | 1.167 |
| `0040_sh_cross_slope_20_2mps_10kg_t001` | completed | 1886268734 | True | False | 44.537 | 39.706 | 0.163 | 0.726 | 0.677 |
| `0041_sh_push_stand_250n_12-5kg_t001` | completed | 2939752485 | True | True | 96.676 | 92.597 | n/a | n/a | 0.025 |
| `0042_sh_push_stand_250n_15kg_t001` | completed | 2863769259 | True | True | 96.572 | 91.499 | n/a | n/a | 0.025 |
| `0043_sh_push_stand_600n_0kg_t001` | completed | 3127509704 | True | False | 91.116 | 73.479 | n/a | n/a | 0.114 |
| `0044_sh_push_moving_5mps_400n_0kg_t001` | completed | 1679280921 | True | False | 66.401 | 48.820 | 0.254 | 0.764 | 1.279 |
| `0045_sh_push_stand_600n_5kg_t001` | completed | 1935271645 | True | False | 92.922 | 79.448 | n/a | n/a | 0.064 |
| `0046_sh_push_moving_5mps_400n_5kg_t001` | completed | 1738665338 | True | False | 67.533 | 50.822 | 0.225 | 0.652 | 1.233 |
| `0047_sh_push_stand_600n_10kg_t001` | completed | 790657939 | True | False | 92.550 | 79.722 | n/a | n/a | 0.056 |
| `0048_sh_push_moving_5mps_400n_10kg_t001` | completed | 841562790 | True | False | 69.933 | 57.772 | 0.210 | 0.587 | 1.285 |
| `0049_sh_push_stand_diag_400n_10kg_t001` | completed | 1056533305 | True | False | 95.058 | 85.741 | n/a | n/a | 0.119 |
| `0050_sh_push_stand_250n_5kg_lowgrip_t001` | completed | 671228260 | True | True | 95.535 | 90.448 | n/a | n/a | 0.034 |
| `0051_sh_push_slope_up_25_stand_400n_10kg_t001` | completed | 2292612728 | True | False | 80.991 | 53.546 | n/a | n/a | 0.349 |
| `0052_sh_push_slope_down_20_stand_250n_5kg_t001` | completed | 3936022570 | True | False | 83.814 | 75.520 | n/a | n/a | 0.134 |
| `0053_sh_impulses_3p5mps_5kg_t001` | completed | 989813970 | True | False | 70.690 | 55.987 | 0.216 | 0.528 | 0.678 |
| `0054_sh_impulses_3p5mps_10kg_t001` | completed | 3325015488 | True | False | 72.842 | 59.602 | 0.215 | 0.469 | 0.695 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 54 | 1.354 | 0.4192 | -0.1248 | 4.707 | -4.327 | 8.671 |
| vx_err_rms | 54 | 0.902 | 0.4817 | 0.02479 | 3.294 | 0.02243 | 6.381 |
| pitch_abs_max | 54 | 0.2435 | 0.1678 | 0.0138 | 0.6701 | 0.01078 | 1.149 |
| saturated_frac_worst_joint | 54 | 0.05623 | 0 | 0 | 0.2929 | 0 | 0.4633 |
| energy_J | 54 | 2508 | 775.4 | 39.78 | 7912 | 33.46 | 1.452e+04 |
| action_score_mean_0_100 | 54 | 75.23 | 74.75 | 44 | 96.76 | 37.13 | 97.52 |
| action_score_p10_0_100 | 54 | 67.62 | 65.6 | 35.88 | 93.37 | 33.26 | 94.64 |
| mean_vx_body_mps | 54 | 1.356 | 0.4197 | -0.1249 | 4.711 | -4.333 | 8.679 |
| max_sustained_forward_2s_mps | 54 | 1.708 | 0.5297 | 0 | 5.402 | 0 | 12.33 |
| cot_abs | 28 | 0.7462 | 0.6749 | 0.2696 | 1.522 | 0.1252 | 1.997 |
| cot_positive | 28 | 0.5628 | 0.4416 | 0.1025 | 1.384 | 0.05303 | 1.55 |
| cot_signed | 28 | 0.3794 | 0.2267 | -0.05798 | 1.185 | -0.06827 | 1.257 |
| time_to_80pct_command_s | 22 | 0.8917 | 0.8095 | 0.187 | 1.748 | 0.161 | 2.079 |
| max_command_overspeed_mps | 54 | 0.5527 | 0 | 0 | 2.389 | 0 | 10.2 |
