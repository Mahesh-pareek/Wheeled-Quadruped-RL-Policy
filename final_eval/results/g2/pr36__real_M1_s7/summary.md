# Backtest: 20261128T210538Z

- Mode: **nominal**
- Started: 2026-11-28T21:05:38+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 20/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13804; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 58.095/100.
- Grades: GOOD 170, WATCH 5599, POOR 8035.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 43.523 | 0.500 |
| Body stability | 81.408 | 0.250 |
| Action smoothness | 18.496 | 0.100 |
| Actuator headroom | 94.214 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.497 m/s | 0.828 |
| speed_terrain | 19 | 0.0% | 6.166 m/s | 0.914 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 5 |
| safety:self_collision | 1 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 59.903 | 51.892 | 0.369 | 0.914 | 2.829 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 59.322 | 51.346 | 0.294 | 0.742 | 2.970 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 53.485 | 43.259 | 0.382 | 0.898 | 3.446 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 55.781 | 46.660 | 0.341 | 0.885 | 3.140 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 55.047 | 44.038 | 0.330 | 0.849 | 2.888 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 59.515 | 49.577 | 0.305 | 0.765 | 3.303 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 53.769 | 42.937 | 0.408 | 0.985 | 3.664 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 55.791 | 46.849 | 0.356 | 0.905 | 3.285 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 55.203 | 46.715 | 0.315 | 0.784 | 3.498 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 54.797 | 44.012 | 0.355 | 0.870 | 3.163 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 60.177 | 52.234 | 0.359 | 0.898 | 2.787 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 60.490 | 52.947 | 0.371 | 0.913 | 2.849 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 59.554 | 51.059 | 0.377 | 0.920 | 2.897 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | False | False | 72.839 | 64.974 | n/a | n/a | 1.022 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 64.617 | 56.182 | 0.635 | 1.151 | 1.781 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 58.308 | 48.499 | 0.273 | 0.816 | 2.304 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 61.710 | 55.569 | 0.487 | 1.029 | 3.491 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 55.689 | 46.600 | 0.345 | 0.894 | 2.748 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 54.121 | 43.205 | 0.344 | 0.924 | 3.333 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 61.303 | 45.018 | 0.405 | 1.033 | 3.413 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 57.897 | 44.446 | 0.395 | 0.935 | 3.136 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.388 | 5.644 | 3.825 | 6.043 | 2.713 | 6.645 |
| vx_err_rms | 21 | 2.95 | 3.136 | 1.781 | 3.498 | 1.022 | 3.664 |
| pitch_abs_max | 21 | 0.1637 | 0.1614 | 0.1115 | 0.2125 | 0.1107 | 0.2599 |
| saturated_frac_worst_joint | 21 | 0.9624 | 0.9996 | 0.712 | 0.9997 | 0.6093 | 0.9998 |
| energy_J | 21 | 1.553e+04 | 1.571e+04 | 3971 | 2.178e+04 | 1178 | 2.467e+04 |
| action_score_mean_0_100 | 21 | 58.54 | 58.31 | 53.77 | 64.62 | 53.49 | 72.84 |
| action_score_p10_0_100 | 21 | 48.95 | 46.85 | 43.21 | 56.18 | 42.94 | 64.97 |
| mean_vx_body_mps | 21 | 5.394 | 5.649 | 3.825 | 6.046 | 2.725 | 6.649 |
| max_sustained_forward_2s_mps | 21 | 6.198 | 6.454 | 4.644 | 6.708 | 2.911 | 7.219 |
| cot_abs | 20 | 0.9054 | 0.9014 | 0.7635 | 1.039 | 0.7416 | 1.151 |
| cot_positive | 20 | 0.6388 | 0.6321 | 0.5339 | 0.7644 | 0.5179 | 0.8931 |
| cot_signed | 20 | 0.3723 | 0.3571 | 0.2931 | 0.4942 | 0.273 | 0.6355 |
| finish_cot_abs | 9 | 0.9349 | 0.9282 | 0.7745 | 1.118 | 0.7421 | 1.153 |
| finish_cot_signed | 9 | 0.3965 | 0.377 | 0.2829 | 0.5835 | 0.2752 | 0.6365 |
| finish_100m_s | 8 | 17.28 | 17.21 | 15.78 | 19.16 | 15.16 | 20.15 |
| time_to_80pct_command_s | 10 | 5.633 | 7.046 | 0.8971 | 8.986 | 0.603 | 9.92 |
| max_command_overspeed_mps | 21 | 0.06477 | 0 | 0 | 0.627 | 0 | 0.733 |
