# Backtest: 20261128T210905Z

- Mode: **nominal**
- Started: 2026-11-28T21:09:05+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14225; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 57.381/100.
- Grades: GOOD 238, WATCH 4650, POOR 9337.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 39.475 | 0.500 |
| Body stability | 84.904 | 0.250 |
| Action smoothness | 15.776 | 0.100 |
| Actuator headroom | 98.929 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.787 m/s | 0.809 |
| speed_terrain | 19 | 10.5% | 5.853 m/s | 0.870 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 7 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 60.838 | 51.972 | 0.317 | 0.953 | 3.375 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 54.858 | 48.131 | 0.231 | 0.664 | 3.430 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 55.330 | 44.513 | 0.306 | 0.805 | 3.276 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 53.371 | 44.804 | 0.303 | 0.872 | 3.886 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 56.248 | 43.139 | 0.294 | 0.807 | 3.027 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 56.086 | 45.253 | 0.264 | 0.689 | 3.244 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 56.535 | 46.234 | 0.320 | 0.829 | 3.493 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 54.726 | 44.374 | 0.312 | 0.873 | 4.133 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 56.285 | 47.906 | 0.277 | 0.750 | 4.352 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 55.284 | 43.211 | 0.304 | 0.812 | 3.284 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 57.007 | 49.218 | 0.308 | 0.930 | 3.321 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 57.616 | 50.237 | 0.320 | 0.959 | 3.419 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 59.758 | 51.142 | 0.325 | 0.967 | 3.526 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 72.508 | 60.228 | 0.562 | 0.763 | 0.791 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 63.644 | 51.695 | 0.568 | 0.920 | 1.922 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 58.167 | 46.361 | 0.228 | 0.791 | 2.670 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 56.361 | 50.543 | 0.437 | 1.089 | 4.360 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 53.682 | 46.046 | 0.302 | 0.936 | 3.189 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 55.481 | 43.812 | 0.305 | 0.829 | 3.149 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 63.364 | 45.567 | 0.324 | 0.921 | 3.654 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 56.987 | 48.021 | 0.343 | 0.994 | 3.679 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.942 | 5.227 | 3.245 | 5.83 | 2.796 | 6.089 |
| vx_err_rms | 21 | 3.294 | 3.375 | 1.922 | 4.352 | 0.7915 | 4.36 |
| pitch_abs_max | 21 | 0.1726 | 0.1726 | 0.1394 | 0.2328 | 0.07807 | 0.2373 |
| saturated_frac_worst_joint | 21 | 0.2235 | 0.199 | 0.1665 | 0.4289 | 0.1047 | 0.4553 |
| energy_J | 21 | 1.411e+04 | 1.208e+04 | 3149 | 2.285e+04 | 2593 | 2.634e+04 |
| action_score_mean_0_100 | 21 | 57.82 | 56.36 | 53.68 | 63.64 | 53.37 | 72.51 |
| action_score_p10_0_100 | 21 | 47.73 | 46.36 | 43.21 | 51.97 | 43.14 | 60.23 |
| mean_vx_body_mps | 21 | 4.946 | 5.23 | 3.245 | 5.836 | 2.801 | 6.092 |
| max_sustained_forward_2s_mps | 21 | 5.847 | 6.074 | 4.102 | 6.715 | 3.336 | 6.874 |
| cot_abs | 21 | 0.8645 | 0.8721 | 0.6887 | 0.9939 | 0.6643 | 1.089 |
| cot_positive | 21 | 0.5977 | 0.5924 | 0.4761 | 0.7436 | 0.4475 | 0.763 |
| cot_signed | 21 | 0.3309 | 0.3077 | 0.2306 | 0.562 | 0.2279 | 0.5675 |
| finish_cot_abs | 10 | 0.9162 | 0.9579 | 0.7144 | 1.071 | 0.6736 | 1.141 |
| finish_cot_signed | 10 | 0.3664 | 0.3264 | 0.2322 | 0.5666 | 0.2308 | 0.5693 |
| finish_100m_s | 8 | 19.82 | 19.49 | 17.45 | 23.36 | 16.62 | 25.09 |
| time_to_80pct_command_s | 8 | 4.496 | 5.121 | 0.9224 | 7.013 | 0.588 | 7.042 |
| max_command_overspeed_mps | 21 | 0.03811 | 0 | 0 | 0.0383 | 0 | 0.762 |
