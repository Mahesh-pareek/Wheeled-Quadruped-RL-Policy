# Backtest: 20261130T185619Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:19+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 19/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13148; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.490/100.
- Grades: GOOD 334, WATCH 6348, POOR 6466.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 46.969 | 0.500 |
| Body stability | 82.785 | 0.250 |
| Action smoothness | 15.546 | 0.100 |
| Actuator headroom | 98.365 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 7.270 m/s | 1.055 |
| speed_terrain | 19 | 10.5% | 6.091 m/s | 0.986 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 8 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 7 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 60.173 | 50.953 | 0.350 | 1.151 | 2.630 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 62.044 | 53.462 | 0.280 | 0.959 | 3.304 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 60.524 | 48.246 | 0.344 | 0.929 | 3.946 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 56.593 | 47.851 | 0.343 | 1.065 | 3.961 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 61.228 | 49.523 | 0.343 | 1.041 | 3.124 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 58.259 | 48.472 | 0.333 | 0.974 | 3.467 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 59.323 | 46.486 | 0.370 | 0.977 | 4.172 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 59.463 | 52.978 | 0.331 | 0.758 | 4.801 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 61.953 | 52.957 | 0.310 | 0.865 | 4.564 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | False | False | 59.845 | 48.755 | n/a | n/a | 4.715 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 59.350 | 49.980 | 0.327 | 1.000 | 3.269 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 60.180 | 51.072 | 0.327 | 1.031 | 3.146 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 60.657 | 50.537 | 0.351 | 1.197 | 2.286 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 72.731 | 59.470 | 0.563 | 0.763 | 0.791 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 64.071 | 51.125 | 0.567 | 0.920 | 1.923 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 59.263 | 48.902 | 0.263 | 0.999 | 2.298 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 61.176 | 52.859 | 0.419 | 1.177 | 3.993 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 55.820 | 46.155 | 0.315 | 0.971 | 3.289 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 69.871 | 47.960 | 0.323 | 1.030 | 2.924 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | False | False | 55.182 | 45.443 | n/a | n/a | 5.121 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 58.010 | 45.768 | 0.351 | 1.061 | 3.543 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.856 | 4.935 | 3.243 | 6.724 | 2.793 | 6.76 |
| vx_err_rms | 21 | 3.394 | 3.304 | 1.923 | 4.801 | 0.7909 | 5.121 |
| pitch_abs_max | 21 | 0.1915 | 0.1719 | 0.1448 | 0.2574 | 0.1403 | 0.3646 |
| saturated_frac_worst_joint | 21 | 0.2158 | 0.2075 | 0.1281 | 0.4463 | 0.105 | 0.4507 |
| energy_J | 21 | 1.584e+04 | 1.397e+04 | 3151 | 2.871e+04 | 2591 | 2.881e+04 |
| action_score_mean_0_100 | 21 | 60.75 | 60.17 | 55.82 | 69.87 | 55.18 | 72.73 |
| action_score_p10_0_100 | 21 | 49.95 | 49.52 | 45.77 | 53.46 | 45.44 | 59.47 |
| mean_vx_body_mps | 21 | 4.861 | 4.94 | 3.243 | 6.729 | 2.799 | 6.764 |
| max_sustained_forward_2s_mps | 21 | 6.204 | 6.53 | 4.081 | 7.667 | 3.326 | 8.409 |
| cot_abs | 19 | 0.9931 | 0.9985 | 0.7622 | 1.179 | 0.7582 | 1.197 |
| cot_positive | 19 | 0.6757 | 0.6736 | 0.5832 | 0.7764 | 0.5448 | 0.7981 |
| cot_signed | 19 | 0.3584 | 0.3426 | 0.2785 | 0.563 | 0.2626 | 0.5666 |
| finish_cot_abs | 10 | 1.038 | 1.019 | 0.8356 | 1.222 | 0.7641 | 1.229 |
| finish_cot_signed | 10 | 0.3831 | 0.3449 | 0.2743 | 0.5664 | 0.2651 | 0.5687 |
| finish_100m_s | 8 | 17.96 | 18.29 | 14.98 | 21.38 | 14.97 | 22.48 |
| time_to_80pct_command_s | 15 | 4.613 | 4.815 | 1.255 | 7.822 | 0.5875 | 8.122 |
| max_command_overspeed_mps | 21 | 0.04334 | 0 | 0 | 0.132 | 0 | 0.7649 |
