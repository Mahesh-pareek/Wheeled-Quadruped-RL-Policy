# Backtest: 20261130T185659Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:59+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 19; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 20/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 15226; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.900/100.
- Grades: GOOD 233, WATCH 5833, POOR 9160.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 38.281 | 0.500 |
| Body stability | 83.048 | 0.250 |
| Action smoothness | 25.166 | 0.100 |
| Actuator headroom | 96.544 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.010 m/s | 0.775 |
| speed_terrain | 19 | 5.3% | 5.662 m/s | 0.867 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 8 |
| safety:self_collision | 1 |
| terrain_coverage_exit | 8 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 55.608 | 44.534 | 0.427 | 0.856 | 3.819 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 56.904 | 46.023 | 0.303 | 0.694 | 3.487 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 57.564 | 43.084 | 0.369 | 0.844 | 4.126 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | False | False | 54.479 | 42.446 | n/a | n/a | 3.907 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 57.455 | 43.992 | 0.377 | 0.858 | 4.085 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 56.992 | 46.757 | 0.289 | 0.670 | 3.333 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 56.439 | 44.745 | 0.383 | 0.894 | 4.097 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 57.608 | 48.340 | 0.363 | 0.840 | 4.397 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 58.252 | 50.378 | 0.376 | 0.837 | 4.809 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 57.321 | 45.645 | 0.367 | 0.876 | 3.804 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 56.314 | 44.537 | 0.413 | 0.839 | 3.753 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 55.481 | 45.108 | 0.427 | 0.868 | 3.802 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 56.290 | 45.200 | 0.395 | 0.927 | 3.578 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 65.799 | 53.311 | 0.588 | 0.820 | 0.794 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 64.338 | 52.737 | 0.594 | 0.956 | 2.187 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 56.566 | 43.880 | 0.316 | 0.701 | 3.522 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 56.801 | 47.395 | 0.485 | 1.076 | 4.171 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 53.032 | 43.160 | 0.408 | 0.831 | 3.786 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 56.031 | 41.185 | 0.370 | 0.895 | 4.016 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 66.043 | 44.721 | 0.375 | 0.926 | 3.727 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 53.764 | 41.256 | 0.404 | 0.952 | 4.193 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.465 | 4.77 | 2.808 | 5.193 | 2.685 | 5.309 |
| vx_err_rms | 21 | 3.685 | 3.804 | 2.187 | 4.397 | 0.7943 | 4.809 |
| pitch_abs_max | 21 | 0.2946 | 0.2705 | 0.2089 | 0.4252 | 0.1994 | 0.4827 |
| saturated_frac_worst_joint | 21 | 0.8156 | 0.8529 | 0.6605 | 0.9619 | 0.4223 | 0.9622 |
| energy_J | 21 | 1.342e+04 | 1.175e+04 | 3243 | 2.156e+04 | 2761 | 2.745e+04 |
| action_score_mean_0_100 | 21 | 57.58 | 56.8 | 53.76 | 65.8 | 53.03 | 66.04 |
| action_score_p10_0_100 | 21 | 45.64 | 44.74 | 41.26 | 52.74 | 41.18 | 53.31 |
| mean_vx_body_mps | 21 | 4.469 | 4.773 | 2.808 | 5.197 | 2.689 | 5.313 |
| max_sustained_forward_2s_mps | 21 | 5.695 | 5.944 | 3.968 | 6.361 | 3.193 | 6.416 |
| cot_abs | 20 | 0.8579 | 0.857 | 0.6924 | 0.962 | 0.6695 | 1.076 |
| cot_positive | 20 | 0.6296 | 0.6292 | 0.4973 | 0.7755 | 0.4792 | 0.7806 |
| cot_signed | 20 | 0.4014 | 0.3802 | 0.3022 | 0.5885 | 0.289 | 0.5943 |
| finish_cot_abs | 10 | 0.8764 | 0.8694 | 0.6967 | 1.086 | 0.6925 | 1.195 |
| finish_cot_signed | 10 | 0.4446 | 0.4273 | 0.3087 | 0.5891 | 0.3024 | 0.5925 |
| finish_100m_s | 8 | 21.15 | 20.95 | 19.34 | 23.98 | 19.21 | 25.2 |
| time_to_80pct_command_s | 11 | 4.295 | 3.886 | 1.928 | 6.306 | 0.5385 | 6.491 |
| max_command_overspeed_mps | 21 | 0.03708 | 0 | 0 | 0.3502 | 0 | 0.4285 |
