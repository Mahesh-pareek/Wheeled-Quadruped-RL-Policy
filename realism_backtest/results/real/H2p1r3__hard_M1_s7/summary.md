# Backtest: 20261130T185719Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:19+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 20/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13213; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.477/100.
- Grades: GOOD 30, WATCH 4894, POOR 8289.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 40.218 | 0.500 |
| Body stability | 81.849 | 0.250 |
| Action smoothness | 11.650 | 0.100 |
| Actuator headroom | 98.270 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.306 m/s | 0.885 |
| speed_terrain | 19 | 5.3% | 6.331 m/s | 0.915 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 7 |
| safety:self_collision | 1 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 58.915 | 47.351 | 0.333 | 0.995 | 2.980 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 56.707 | 45.993 | 0.244 | 0.775 | 3.407 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 54.348 | 39.079 | 0.288 | 0.848 | 3.205 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 58.019 | 48.190 | 0.312 | 0.899 | 4.292 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 54.391 | 39.567 | 0.274 | 0.801 | 3.217 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 51.198 | 39.899 | 0.256 | 0.742 | 3.119 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | False | False | 51.369 | 37.773 | n/a | n/a | 3.527 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 56.032 | 44.370 | 0.308 | 0.984 | 3.635 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 55.744 | 45.135 | 0.265 | 0.809 | 4.194 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 49.095 | 36.086 | 0.310 | 0.892 | 2.753 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 58.271 | 46.100 | 0.324 | 0.981 | 2.960 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 58.652 | 47.465 | 0.334 | 0.967 | 3.343 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 59.961 | 49.301 | 0.338 | 0.972 | 3.339 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 69.860 | 58.075 | 0.566 | 0.802 | 0.830 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 61.492 | 48.532 | 0.563 | 0.932 | 1.949 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 58.191 | 46.703 | 0.254 | 0.902 | 2.566 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 57.253 | 48.458 | 0.413 | 1.094 | 3.619 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 51.150 | 43.553 | 0.317 | 0.983 | 2.916 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 52.509 | 40.300 | 0.294 | 0.852 | 3.025 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 53.966 | 42.055 | 0.329 | 1.041 | 3.970 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 58.175 | 45.320 | 0.353 | 0.968 | 3.735 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.238 | 5.373 | 3.408 | 6.243 | 2.803 | 6.298 |
| vx_err_rms | 21 | 3.17 | 3.217 | 1.949 | 4.194 | 0.8299 | 4.292 |
| pitch_abs_max | 21 | 0.2654 | 0.2625 | 0.1932 | 0.3216 | 0.188 | 0.3437 |
| saturated_frac_worst_joint | 21 | 0.2306 | 0.2151 | 0.1704 | 0.4132 | 0.1695 | 0.459 |
| energy_J | 21 | 1.503e+04 | 1.275e+04 | 3178 | 2.401e+04 | 2737 | 2.681e+04 |
| action_score_mean_0_100 | 21 | 56.44 | 56.71 | 51.15 | 61.49 | 49.09 | 69.86 |
| action_score_p10_0_100 | 21 | 44.73 | 45.32 | 37.77 | 49.3 | 36.09 | 58.08 |
| mean_vx_body_mps | 21 | 5.244 | 5.378 | 3.419 | 6.248 | 2.808 | 6.306 |
| max_sustained_forward_2s_mps | 21 | 6.328 | 6.42 | 4.164 | 7.429 | 3.424 | 7.461 |
| cot_abs | 20 | 0.9119 | 0.917 | 0.7734 | 1.043 | 0.742 | 1.094 |
| cot_positive | 20 | 0.6228 | 0.6481 | 0.5092 | 0.7477 | 0.499 | 0.7536 |
| cot_signed | 20 | 0.3338 | 0.3147 | 0.2537 | 0.5633 | 0.2444 | 0.5662 |
| finish_cot_abs | 10 | 0.9598 | 0.9882 | 0.798 | 1.091 | 0.7917 | 1.146 |
| finish_cot_signed | 10 | 0.3755 | 0.3419 | 0.2529 | 0.5657 | 0.2497 | 0.5687 |
| finish_100m_s | 8 | 18.5 | 18.57 | 16.69 | 20.29 | 16.17 | 20.91 |
| time_to_80pct_command_s | 11 | 3.73 | 3.387 | 1.187 | 6.78 | 0.6 | 7.205 |
| max_command_overspeed_mps | 21 | 0.03904 | 0 | 0 | 0.006294 | 0 | 0.8134 |
