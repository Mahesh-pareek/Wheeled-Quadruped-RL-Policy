# Backtest: 20261130T185659Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:59+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 14/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 15028; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.984/100.
- Grades: GOOD 482, WATCH 7567, POOR 6979.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 44.626 | 0.500 |
| Body stability | 85.883 | 0.250 |
| Action smoothness | 24.319 | 0.100 |
| Actuator headroom | 98.457 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.433 m/s | 0.974 |
| speed_terrain | 19 | 5.3% | 5.306 m/s | 0.879 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 10 |
| insufficient_progress | 12 |
| safety:self_collision | 7 |
| terrain_coverage_exit | 3 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 7 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 61.159 | 52.166 | 0.330 | 0.974 | 3.917 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | False | False | 63.026 | 54.675 | n/a | n/a | 4.375 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | False | False | 59.383 | 49.146 | n/a | n/a | 4.300 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 56.548 | 49.688 | 0.280 | 0.740 | 4.487 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | False | False | 60.327 | 48.427 | n/a | n/a | 4.243 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | False | False | 57.263 | 47.228 | n/a | n/a | 4.404 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 57.400 | 46.549 | 0.327 | 0.859 | 4.048 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 55.495 | 49.521 | 0.284 | 0.781 | 4.463 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | False | False | 62.075 | 53.697 | n/a | n/a | 5.083 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | False | False | 60.105 | 48.546 | n/a | n/a | 4.214 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 60.935 | 52.069 | 0.328 | 0.967 | 4.043 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 61.194 | 53.087 | 0.337 | 0.986 | 4.144 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 61.051 | 51.964 | 0.334 | 0.986 | 4.076 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 69.860 | 58.075 | 0.566 | 0.802 | 0.830 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 61.492 | 48.532 | 0.563 | 0.932 | 1.949 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | False | False | 61.271 | 52.389 | n/a | n/a | 4.156 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 61.449 | 54.421 | 0.413 | 0.978 | 4.896 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 56.549 | 46.227 | 0.315 | 1.012 | 3.643 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 71.045 | 47.789 | 0.274 | 0.708 | 3.521 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 65.334 | 47.669 | 0.286 | 0.764 | 3.911 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 59.380 | 46.423 | 0.341 | 0.913 | 4.443 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.059 | 4.253 | 2.651 | 4.701 | 2.513 | 4.976 |
| vx_err_rms | 21 | 3.959 | 4.156 | 1.949 | 4.896 | 0.8299 | 5.083 |
| pitch_abs_max | 21 | 0.2022 | 0.1927 | 0.1789 | 0.2492 | 0.1726 | 0.3131 |
| saturated_frac_worst_joint | 21 | 0.1964 | 0.1935 | 0.093 | 0.4132 | 0.08067 | 0.459 |
| energy_J | 21 | 1.238e+04 | 9518 | 3178 | 2.48e+04 | 2737 | 2.498e+04 |
| action_score_mean_0_100 | 21 | 61.06 | 61.05 | 56.55 | 69.86 | 55.49 | 71.04 |
| action_score_p10_0_100 | 21 | 50.39 | 49.52 | 46.42 | 54.67 | 46.23 | 58.08 |
| mean_vx_body_mps | 21 | 4.063 | 4.256 | 2.651 | 4.703 | 2.513 | 4.979 |
| max_sustained_forward_2s_mps | 21 | 5.318 | 5.422 | 4.164 | 6.137 | 3.424 | 6.246 |
| cot_abs | 14 | 0.8858 | 0.9221 | 0.729 | 0.9953 | 0.7077 | 1.012 |
| cot_positive | 14 | 0.6207 | 0.6498 | 0.5033 | 0.7138 | 0.4909 | 0.7474 |
| cot_signed | 14 | 0.3556 | 0.3292 | 0.2777 | 0.5642 | 0.274 | 0.5662 |
| finish_cot_abs | 8 | 0.9924 | 1.022 | 0.8492 | 1.069 | 0.8058 | 1.075 |
| finish_cot_signed | 8 | 0.412 | 0.3489 | 0.3323 | 0.5664 | 0.3287 | 0.5687 |
| finish_100m_s | 6 | 23.71 | 22.72 | 21.34 | 28.42 | 20.96 | 30.14 |
| time_to_80pct_command_s | 6 | 5.366 | 6.435 | 0.8937 | 9.186 | 0.6 | 9.895 |
| max_command_overspeed_mps | 21 | 0.03904 | 0 | 0 | 0.006294 | 0 | 0.8134 |
