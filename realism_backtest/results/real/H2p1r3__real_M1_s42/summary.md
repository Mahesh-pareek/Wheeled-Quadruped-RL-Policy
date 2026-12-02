# Backtest: 20261130T185619Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:19+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12798; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 52.125/100.
- Grades: GOOD 267, WATCH 2803, POOR 9728.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 31.820 | 0.500 |
| Body stability | 80.351 | 0.250 |
| Action smoothness | 13.422 | 0.100 |
| Actuator headroom | 98.564 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.903 m/s | 0.863 |
| speed_terrain | 19 | 10.5% | 6.890 m/s | 0.925 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 6 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 51.869 | 40.013 | 0.317 | 0.970 | 2.922 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 52.560 | 38.824 | 0.234 | 0.755 | 3.276 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 46.183 | 35.052 | 0.339 | 0.953 | 2.872 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 48.240 | 36.515 | 0.351 | 1.043 | 3.618 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 48.647 | 35.130 | 0.287 | 0.889 | 2.669 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 48.362 | 36.273 | 0.258 | 0.770 | 2.924 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 54.386 | 37.804 | 0.352 | 0.871 | 4.089 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 45.729 | 36.240 | 0.316 | 0.988 | 3.182 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 49.434 | 38.244 | 0.318 | 0.927 | 4.049 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 55.852 | 39.487 | 0.319 | 0.836 | 4.016 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 50.688 | 37.831 | 0.304 | 0.953 | 2.564 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 52.731 | 39.836 | 0.315 | 0.945 | 2.969 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 52.504 | 39.867 | 0.317 | 0.953 | 2.967 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 73.463 | 61.048 | 0.563 | 0.761 | 0.787 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 63.324 | 51.259 | 0.561 | 0.904 | 1.903 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 54.414 | 41.205 | 0.228 | 0.838 | 2.523 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 49.757 | 39.563 | 0.404 | 1.089 | 3.234 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 47.851 | 37.545 | 0.292 | 0.967 | 2.564 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 46.971 | 35.299 | 0.340 | 0.949 | 2.845 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 62.538 | 40.876 | 0.316 | 0.962 | 3.159 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 51.543 | 38.470 | 0.326 | 0.978 | 3.003 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.465 | 5.821 | 3.461 | 6.468 | 2.769 | 6.535 |
| vx_err_rms | 21 | 2.959 | 2.967 | 1.903 | 4.049 | 0.7875 | 4.089 |
| pitch_abs_max | 21 | 0.2874 | 0.2929 | 0.195 | 0.3331 | 0.1771 | 0.3418 |
| saturated_frac_worst_joint | 21 | 0.205 | 0.1747 | 0.1575 | 0.4396 | 0.1347 | 0.4972 |
| energy_J | 21 | 1.516e+04 | 1.479e+04 | 3102 | 2.351e+04 | 2588 | 2.627e+04 |
| action_score_mean_0_100 | 21 | 52.72 | 51.54 | 46.18 | 63.32 | 45.73 | 73.46 |
| action_score_p10_0_100 | 21 | 39.83 | 38.47 | 35.13 | 51.26 | 35.05 | 61.05 |
| mean_vx_body_mps | 21 | 5.47 | 5.826 | 3.468 | 6.472 | 2.775 | 6.54 |
| max_sustained_forward_2s_mps | 21 | 6.891 | 7.057 | 4.118 | 7.953 | 3.275 | 7.97 |
| cot_abs | 21 | 0.9191 | 0.9491 | 0.7612 | 1.043 | 0.7547 | 1.089 |
| cot_positive | 21 | 0.6276 | 0.6351 | 0.5141 | 0.7324 | 0.4942 | 0.7463 |
| cot_signed | 21 | 0.3361 | 0.3173 | 0.2336 | 0.5605 | 0.2285 | 0.5634 |
| finish_cot_abs | 10 | 0.9265 | 0.9526 | 0.7619 | 1.071 | 0.7613 | 1.126 |
| finish_cot_signed | 10 | 0.3581 | 0.3162 | 0.2331 | 0.5638 | 0.2311 | 0.5646 |
| finish_100m_s | 8 | 17.12 | 17.12 | 15.68 | 18.69 | 15.63 | 18.93 |
| time_to_80pct_command_s | 20 | 4.421 | 4.676 | 1.49 | 7.626 | 0.5865 | 8.834 |
| max_command_overspeed_mps | 21 | 0.03465 | 0 | 0 | 0 | 0 | 0.7277 |
