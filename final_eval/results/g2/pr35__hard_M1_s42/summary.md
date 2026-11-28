# Backtest: 20261128T205226Z

- Mode: **nominal**
- Started: 2026-11-28T20:52:26+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 19/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13911; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 55.351/100.
- Grades: GOOD 139, WATCH 4775, POOR 8997.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 37.971 | 0.500 |
| Body stability | 81.599 | 0.250 |
| Action smoothness | 17.546 | 0.100 |
| Actuator headroom | 94.739 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 7.613 m/s | 0.939 |
| speed_terrain | 19 | 0.0% | 6.152 m/s | 0.976 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 8 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 8 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 56.481 | 44.988 | 0.356 | 1.011 | 3.489 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 55.699 | 41.801 | 0.298 | 0.866 | 3.351 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 53.261 | 39.359 | 0.355 | 1.016 | 3.681 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | False | False | 51.512 | 34.823 | n/a | n/a | 5.546 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 52.098 | 39.928 | 0.358 | 1.019 | 3.427 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 49.962 | 38.734 | 0.304 | 0.865 | 3.269 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 52.170 | 40.001 | 0.375 | 1.061 | 3.630 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 56.570 | 43.105 | 0.340 | 0.911 | 4.171 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 59.859 | 44.499 | 0.299 | 0.804 | 4.733 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 54.347 | 41.367 | 0.356 | 0.982 | 3.804 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | False | False | 53.205 | 36.106 | n/a | n/a | 4.002 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 56.721 | 44.774 | 0.358 | 1.010 | 3.448 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 55.867 | 43.601 | 0.362 | 1.024 | 3.568 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | False | 69.713 | 55.717 | 0.304 | 0.757 | 0.809 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 61.862 | 50.732 | 0.347 | 0.962 | 2.023 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 51.280 | 39.853 | 0.271 | 0.862 | 3.161 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 57.532 | 45.889 | 0.459 | 1.135 | 4.210 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 52.003 | 41.598 | 0.329 | 0.919 | 3.652 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 51.329 | 36.487 | 0.405 | 1.132 | 4.034 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 59.632 | 39.392 | 0.392 | 1.084 | 4.196 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 55.157 | 41.307 | 0.379 | 1.048 | 3.859 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.715 | 5.016 | 3.189 | 5.595 | 2.663 | 5.843 |
| vx_err_rms | 21 | 3.622 | 3.652 | 2.023 | 4.733 | 0.8085 | 5.546 |
| pitch_abs_max | 21 | 0.3031 | 0.2922 | 0.2333 | 0.3793 | 0.2025 | 0.574 |
| saturated_frac_worst_joint | 21 | 0.4782 | 0.5226 | 0.2156 | 0.6268 | 0.04893 | 0.6307 |
| energy_J | 21 | 1.481e+04 | 1.41e+04 | 3315 | 2.562e+04 | 2597 | 2.83e+04 |
| action_score_mean_0_100 | 21 | 55.54 | 55.16 | 51.28 | 61.86 | 49.96 | 69.71 |
| action_score_p10_0_100 | 21 | 42.1 | 41.37 | 36.11 | 50.73 | 34.82 | 55.72 |
| mean_vx_body_mps | 21 | 4.72 | 5.022 | 3.196 | 5.598 | 2.669 | 5.849 |
| max_sustained_forward_2s_mps | 21 | 6.291 | 6.661 | 4.151 | 7.769 | 3.13 | 8.096 |
| cot_abs | 19 | 0.9719 | 1.01 | 0.7989 | 1.132 | 0.7568 | 1.135 |
| cot_positive | 19 | 0.6609 | 0.6834 | 0.549 | 0.7712 | 0.5303 | 0.7971 |
| cot_signed | 19 | 0.3498 | 0.3556 | 0.2952 | 0.4105 | 0.2707 | 0.4591 |
| finish_cot_abs | 9 | 0.9886 | 1.003 | 0.8047 | 1.184 | 0.7567 | 1.23 |
| finish_cot_signed | 9 | 0.3571 | 0.3593 | 0.2863 | 0.4563 | 0.2762 | 0.4977 |
| finish_100m_s | 7 | 20.49 | 19.57 | 18.21 | 23.86 | 18.21 | 24.7 |
| time_to_80pct_command_s | 16 | 3.735 | 2.971 | 1.464 | 7.547 | 0.8415 | 17.58 |
| max_command_overspeed_mps | 21 | 0.01553 | 0 | 0 | 0.02569 | 0 | 0.2897 |
