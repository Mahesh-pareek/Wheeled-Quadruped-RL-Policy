# Backtest: 20261128T210339Z

- Mode: **nominal**
- Started: 2026-11-28T21:03:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 20/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14453; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 57.229/100.
- Grades: GOOD 244, WATCH 5394, POOR 8815.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 40.067 | 0.500 |
| Body stability | 82.181 | 0.250 |
| Action smoothness | 22.211 | 0.100 |
| Actuator headroom | 96.196 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.515 m/s | 0.771 |
| speed_terrain | 19 | 10.5% | 5.841 m/s | 0.877 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 7 |
| insufficient_progress | 5 |
| safety:self_collision | 1 |
| terrain_coverage_exit | 7 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 57.615 | 45.046 | 0.397 | 0.837 | 3.477 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 58.211 | 46.238 | 0.304 | 0.705 | 3.516 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | False | False | 51.062 | 42.828 | n/a | n/a | 6.363 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 58.074 | 47.307 | 0.392 | 0.888 | 4.435 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 56.220 | 43.090 | 0.351 | 0.846 | 3.180 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 57.661 | 47.607 | 0.303 | 0.707 | 3.424 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 56.975 | 46.029 | 0.395 | 0.913 | 4.141 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 55.831 | 44.675 | 0.412 | 0.938 | 4.501 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 58.590 | 50.764 | 0.356 | 0.793 | 4.688 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 56.289 | 43.989 | 0.359 | 0.894 | 3.309 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 56.915 | 45.082 | 0.401 | 0.841 | 3.662 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 53.774 | 43.078 | 0.394 | 0.987 | 3.380 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 56.811 | 44.997 | 0.375 | 0.877 | 3.295 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 71.047 | 65.565 | 0.560 | 0.720 | 0.788 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 60.777 | 50.068 | 0.579 | 0.957 | 1.932 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 56.518 | 43.953 | 0.292 | 0.731 | 2.996 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 55.202 | 45.828 | 0.468 | 0.959 | 3.567 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 54.189 | 44.227 | 0.392 | 0.834 | 3.601 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 67.499 | 42.318 | 0.375 | 0.964 | 3.347 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 56.051 | 42.039 | 0.400 | 0.952 | 4.462 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 54.100 | 41.455 | 0.401 | 0.984 | 3.349 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.608 | 5.043 | 2.749 | 5.519 | 2.233 | 5.849 |
| vx_err_rms | 21 | 3.591 | 3.477 | 1.932 | 4.688 | 0.7883 | 6.363 |
| pitch_abs_max | 21 | 0.257 | 0.2412 | 0.1699 | 0.3651 | 0.1682 | 0.4197 |
| saturated_frac_worst_joint | 21 | 0.8421 | 0.8851 | 0.6071 | 0.9807 | 0.47 | 0.9874 |
| energy_J | 21 | 1.367e+04 | 1.519e+04 | 2425 | 2.288e+04 | 1224 | 2.444e+04 |
| action_score_mean_0_100 | 21 | 57.59 | 56.81 | 53.77 | 67.5 | 51.06 | 71.05 |
| action_score_p10_0_100 | 21 | 46.01 | 45 | 42.04 | 50.76 | 41.45 | 65.56 |
| mean_vx_body_mps | 21 | 4.614 | 5.046 | 2.754 | 5.523 | 2.265 | 5.853 |
| max_sustained_forward_2s_mps | 21 | 5.906 | 6.355 | 3.148 | 7.344 | 0 | 7.876 |
| cot_abs | 20 | 0.8664 | 0.8824 | 0.707 | 0.9846 | 0.7055 | 0.9868 |
| cot_positive | 20 | 0.6309 | 0.6334 | 0.5052 | 0.7163 | 0.5046 | 0.7681 |
| cot_signed | 20 | 0.3954 | 0.3933 | 0.3027 | 0.5613 | 0.2915 | 0.5788 |
| finish_cot_abs | 11 | 0.862 | 0.8479 | 0.7136 | 1.032 | 0.7099 | 1.069 |
| finish_cot_signed | 11 | 0.4184 | 0.3976 | 0.2997 | 0.5687 | 0.2938 | 0.579 |
| finish_100m_s | 9 | 19.41 | 19.55 | 17.58 | 21.21 | 17.22 | 21.8 |
| time_to_80pct_command_s | 16 | 4.119 | 3.571 | 1.383 | 7.227 | 0.519 | 8.558 |
| max_command_overspeed_mps | 21 | 0.04306 | 0 | 0 | 0.3748 | 0 | 0.4267 |
