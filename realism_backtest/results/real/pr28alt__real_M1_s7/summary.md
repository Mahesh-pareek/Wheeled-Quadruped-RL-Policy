# Backtest: 20261130T185739Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14517; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 58.021/100.
- Grades: GOOD 489, WATCH 4710, POOR 9318.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 40.334 | 0.500 |
| Body stability | 85.141 | 0.250 |
| Action smoothness | 17.281 | 0.100 |
| Actuator headroom | 98.939 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.739 m/s | 0.811 |
| speed_terrain | 19 | 10.5% | 5.822 m/s | 0.868 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 8 |
| terrain_coverage_exit | 8 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 60.007 | 51.241 | 0.318 | 0.949 | 3.423 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 54.977 | 48.125 | 0.231 | 0.673 | 3.419 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 56.179 | 44.945 | 0.305 | 0.804 | 3.257 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 54.246 | 44.991 | 0.305 | 0.868 | 3.987 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 57.323 | 43.235 | 0.295 | 0.809 | 3.085 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 55.447 | 44.811 | 0.261 | 0.691 | 3.204 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 54.776 | 43.178 | 0.317 | 0.839 | 3.527 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 53.118 | 43.749 | 0.315 | 0.871 | 4.144 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 56.142 | 47.782 | 0.274 | 0.743 | 4.300 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 53.396 | 42.209 | 0.295 | 0.806 | 3.021 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 58.433 | 50.496 | 0.311 | 0.935 | 3.394 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 57.996 | 50.291 | 0.322 | 0.964 | 3.468 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 59.281 | 50.825 | 0.323 | 0.959 | 3.489 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 72.731 | 59.470 | 0.563 | 0.763 | 0.791 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 64.071 | 51.125 | 0.567 | 0.920 | 1.923 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 58.599 | 46.711 | 0.227 | 0.773 | 2.725 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 56.512 | 50.704 | 0.438 | 1.090 | 4.366 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 54.389 | 46.712 | 0.302 | 0.940 | 3.237 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 67.511 | 44.353 | 0.285 | 0.848 | 2.675 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 63.267 | 45.199 | 0.320 | 0.910 | 3.636 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 57.506 | 49.791 | 0.342 | 0.966 | 3.803 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.827 | 5.137 | 3.212 | 5.819 | 2.793 | 6.02 |
| vx_err_rms | 21 | 3.28 | 3.419 | 1.923 | 4.3 | 0.7909 | 4.366 |
| pitch_abs_max | 21 | 0.1739 | 0.1723 | 0.1392 | 0.2364 | 0.08086 | 0.248 |
| saturated_frac_worst_joint | 21 | 0.2231 | 0.1966 | 0.1183 | 0.4463 | 0.1013 | 0.4507 |
| energy_J | 21 | 1.402e+04 | 1.097e+04 | 3151 | 2.281e+04 | 2591 | 2.639e+04 |
| action_score_mean_0_100 | 21 | 58.38 | 57.32 | 53.4 | 67.51 | 53.12 | 72.73 |
| action_score_p10_0_100 | 21 | 47.62 | 46.71 | 43.18 | 51.24 | 42.21 | 59.47 |
| mean_vx_body_mps | 21 | 4.831 | 5.139 | 3.212 | 5.825 | 2.799 | 6.023 |
| max_sustained_forward_2s_mps | 21 | 5.814 | 6.018 | 4.081 | 6.751 | 3.326 | 6.762 |
| cot_abs | 21 | 0.8628 | 0.8678 | 0.6908 | 0.9659 | 0.6728 | 1.09 |
| cot_positive | 21 | 0.5961 | 0.5932 | 0.4757 | 0.7431 | 0.452 | 0.7642 |
| cot_signed | 21 | 0.3294 | 0.3112 | 0.2312 | 0.5626 | 0.227 | 0.5666 |
| finish_cot_abs | 10 | 0.9153 | 0.9631 | 0.7189 | 1.071 | 0.6819 | 1.143 |
| finish_cot_signed | 10 | 0.367 | 0.3278 | 0.2313 | 0.5664 | 0.2288 | 0.5687 |
| finish_100m_s | 8 | 19.94 | 19.67 | 17.6 | 23.3 | 16.74 | 25.14 |
| time_to_80pct_command_s | 8 | 4.617 | 5.791 | 0.9212 | 7.098 | 0.5875 | 7.356 |
| max_command_overspeed_mps | 21 | 0.03706 | 0 | 0 | 0.01325 | 0 | 0.7649 |
