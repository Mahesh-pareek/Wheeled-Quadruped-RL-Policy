# Backtest: 20261130T185659Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:59+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 20/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13685; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 58.300/100.
- Grades: GOOD 171, WATCH 5570, POOR 7944.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 43.961 | 0.500 |
| Body stability | 81.412 | 0.250 |
| Action smoothness | 18.382 | 0.100 |
| Actuator headroom | 94.188 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.488 m/s | 0.827 |
| speed_terrain | 19 | 0.0% | 6.212 m/s | 0.911 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 4 |
| safety:self_collision | 1 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 59.828 | 51.601 | 0.368 | 0.913 | 2.828 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 59.029 | 50.591 | 0.295 | 0.741 | 2.981 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 57.797 | 48.106 | 0.352 | 0.873 | 3.178 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 55.372 | 46.100 | 0.356 | 0.906 | 3.298 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 55.793 | 45.349 | 0.338 | 0.857 | 2.978 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 59.508 | 49.132 | 0.303 | 0.770 | 3.326 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 53.983 | 43.405 | 0.387 | 0.954 | 3.389 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 55.961 | 47.146 | 0.364 | 0.917 | 3.377 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 55.009 | 47.162 | 0.312 | 0.781 | 3.455 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 54.484 | 44.082 | 0.355 | 0.883 | 3.259 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 59.971 | 51.546 | 0.359 | 0.896 | 2.786 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 60.545 | 52.872 | 0.369 | 0.916 | 2.845 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 59.964 | 51.665 | 0.376 | 0.919 | 2.888 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | False | False | 72.893 | 65.062 | n/a | n/a | 1.022 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 64.416 | 56.570 | 0.634 | 1.155 | 1.781 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 58.424 | 49.060 | 0.271 | 0.816 | 2.301 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 61.575 | 55.380 | 0.487 | 1.028 | 3.498 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 55.615 | 47.080 | 0.343 | 0.892 | 2.735 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 55.678 | 44.352 | 0.357 | 0.871 | 3.286 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 61.517 | 44.969 | 0.405 | 1.029 | 3.416 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 58.068 | 45.829 | 0.395 | 0.935 | 3.126 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.411 | 5.658 | 3.813 | 6.061 | 2.712 | 6.653 |
| vx_err_rms | 21 | 2.941 | 3.126 | 1.781 | 3.455 | 1.022 | 3.498 |
| pitch_abs_max | 21 | 0.1581 | 0.1492 | 0.1163 | 0.2117 | 0.1158 | 0.2188 |
| saturated_frac_worst_joint | 21 | 0.966 | 0.9996 | 0.6866 | 0.9997 | 0.608 | 0.9998 |
| energy_J | 21 | 1.546e+04 | 1.61e+04 | 3985 | 2.168e+04 | 1175 | 2.474e+04 |
| action_score_mean_0_100 | 21 | 58.83 | 58.42 | 54.48 | 64.42 | 53.98 | 72.89 |
| action_score_p10_0_100 | 21 | 49.38 | 48.11 | 44.08 | 56.57 | 43.4 | 65.06 |
| mean_vx_body_mps | 21 | 5.416 | 5.664 | 3.813 | 6.065 | 2.725 | 6.657 |
| max_sustained_forward_2s_mps | 21 | 6.239 | 6.551 | 4.643 | 6.717 | 2.91 | 7.24 |
| cot_abs | 20 | 0.9027 | 0.901 | 0.769 | 1.036 | 0.7413 | 1.155 |
| cot_positive | 20 | 0.637 | 0.6292 | 0.5358 | 0.7645 | 0.5182 | 0.8944 |
| cot_signed | 20 | 0.3714 | 0.3581 | 0.294 | 0.4942 | 0.2707 | 0.6338 |
| finish_cot_abs | 9 | 0.9358 | 0.9298 | 0.7744 | 1.121 | 0.742 | 1.157 |
| finish_cot_signed | 9 | 0.3959 | 0.3748 | 0.2819 | 0.5832 | 0.2729 | 0.635 |
| finish_100m_s | 8 | 17.29 | 17.19 | 15.79 | 19.23 | 15.15 | 20.24 |
| time_to_80pct_command_s | 11 | 5.932 | 6.754 | 0.9312 | 9.043 | 0.603 | 9.923 |
| max_command_overspeed_mps | 21 | 0.06513 | 0 | 0 | 0.6276 | 0 | 0.74 |
