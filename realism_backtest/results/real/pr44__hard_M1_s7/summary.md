# Backtest: 20261130T185639Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 19/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13114; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 57.940/100.
- Grades: GOOD 208, WATCH 5768, POOR 7138.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 39.053 | 0.500 |
| Body stability | 83.930 | 0.250 |
| Action smoothness | 27.138 | 0.100 |
| Actuator headroom | 98.114 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 7.603 m/s | 0.746 |
| speed_terrain | 19 | 0.0% | 6.837 m/s | 0.783 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 6 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 54.870 | 42.712 | 0.351 | 0.797 | 3.202 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 62.508 | 52.811 | 0.259 | 0.695 | 3.070 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 56.240 | 40.722 | 0.354 | 0.749 | 3.950 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 60.083 | 45.118 | 0.355 | 0.771 | 4.323 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 56.411 | 42.994 | 0.381 | 0.765 | 3.567 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 61.382 | 50.863 | 0.324 | 0.658 | 4.071 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 59.634 | 47.786 | 0.414 | 0.848 | 4.169 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | False | False | 61.124 | 47.952 | n/a | n/a | 4.091 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 62.677 | 51.675 | 0.260 | 0.658 | 3.241 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 60.405 | 44.211 | 0.330 | 0.728 | 3.884 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | False | False | 52.686 | 40.149 | n/a | n/a | 3.127 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 57.311 | 44.670 | 0.345 | 0.802 | 2.884 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 53.049 | 41.428 | 0.346 | 0.809 | 2.939 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | False | 81.814 | 63.503 | 0.463 | 0.627 | 0.848 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 67.182 | 53.699 | 0.544 | 0.840 | 2.240 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 54.655 | 41.667 | 0.260 | 0.702 | 3.020 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 58.203 | 47.397 | 0.452 | 0.958 | 3.405 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 48.855 | 39.196 | 0.322 | 0.800 | 3.131 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 59.133 | 41.427 | 0.408 | 0.850 | 4.474 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 57.301 | 40.482 | 0.406 | 0.906 | 4.442 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 56.512 | 42.159 | 0.385 | 0.845 | 3.807 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.195 | 5.247 | 3.133 | 6.415 | 2.463 | 6.431 |
| vx_err_rms | 21 | 3.423 | 3.405 | 2.24 | 4.442 | 0.8478 | 4.474 |
| pitch_abs_max | 21 | 0.2584 | 0.2309 | 0.1882 | 0.3722 | 0.1861 | 0.4418 |
| saturated_frac_worst_joint | 21 | 0.4503 | 0.4739 | 0.3231 | 0.5621 | 0.04419 | 0.5828 |
| energy_J | 21 | 1.246e+04 | 1.191e+04 | 2872 | 1.946e+04 | 2145 | 2.278e+04 |
| action_score_mean_0_100 | 21 | 59.14 | 58.2 | 52.69 | 67.18 | 48.85 | 81.81 |
| action_score_p10_0_100 | 21 | 45.84 | 44.21 | 40.15 | 53.7 | 39.2 | 63.5 |
| mean_vx_body_mps | 21 | 5.201 | 5.251 | 3.137 | 6.421 | 2.468 | 6.436 |
| max_sustained_forward_2s_mps | 21 | 6.91 | 7.235 | 4.126 | 8.296 | 2.815 | 8.481 |
| cot_abs | 19 | 0.7794 | 0.7972 | 0.655 | 0.9117 | 0.6266 | 0.9583 |
| cot_positive | 19 | 0.5728 | 0.5732 | 0.4751 | 0.6932 | 0.4589 | 0.7054 |
| cot_signed | 19 | 0.3662 | 0.3539 | 0.2595 | 0.4708 | 0.2591 | 0.5435 |
| finish_cot_abs | 9 | 0.7898 | 0.8088 | 0.6559 | 0.9308 | 0.6297 | 0.9911 |
| finish_cot_signed | 9 | 0.3752 | 0.3483 | 0.2601 | 0.5133 | 0.2594 | 0.5435 |
| finish_100m_s | 7 | 16.79 | 16.63 | 15.68 | 18.41 | 15.67 | 18.97 |
| time_to_80pct_command_s | 18 | 4.56 | 4.268 | 2.137 | 6.814 | 1.063 | 11.97 |
| max_command_overspeed_mps | 21 | 0.1683 | 0 | 0 | 0.5133 | 0 | 0.9001 |
