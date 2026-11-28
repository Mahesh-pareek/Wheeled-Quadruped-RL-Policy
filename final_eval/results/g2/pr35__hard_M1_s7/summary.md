# Backtest: 20261128T211149Z

- Mode: **nominal**
- Started: 2026-11-28T21:11:49+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 15/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12665; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 55.572/100.
- Grades: GOOD 11, WATCH 4642, POOR 8012.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 38.905 | 0.500 |
| Body stability | 81.397 | 0.250 |
| Action smoothness | 15.933 | 0.100 |
| Actuator headroom | 94.517 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 7.319 m/s | 0.927 |
| speed_terrain | 19 | 0.0% | 5.880 m/s | 1.011 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 10 |
| safety:self_collision | 6 |
| terrain_coverage_exit | 5 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 6 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 56.736 | 45.616 | 0.357 | 1.002 | 3.571 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 55.809 | 44.064 | 0.292 | 0.852 | 3.201 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 54.402 | 41.637 | 0.359 | 1.010 | 3.580 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | False | False | 53.666 | 35.581 | n/a | n/a | 5.861 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 52.814 | 39.021 | 0.374 | 1.019 | 3.572 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 53.062 | 40.824 | 0.305 | 0.834 | 3.688 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 53.045 | 39.956 | 0.407 | 1.144 | 3.803 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | False | False | 52.726 | 35.948 | n/a | n/a | 6.015 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | False | False | 58.603 | 39.638 | n/a | n/a | 5.195 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | False | False | 58.922 | 45.754 | n/a | n/a | 4.452 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 57.616 | 45.291 | 0.353 | 1.000 | 3.667 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 57.025 | 45.899 | 0.358 | 1.012 | 3.615 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 56.296 | 42.733 | 0.368 | 1.039 | 3.521 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | False | False | 71.187 | 63.254 | n/a | n/a | 1.138 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 62.777 | 52.927 | 0.341 | 0.970 | 1.987 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 50.890 | 38.759 | 0.273 | 0.900 | 3.164 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 57.962 | 46.146 | 0.465 | 1.142 | 4.270 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 52.708 | 39.480 | 0.334 | 0.942 | 3.685 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 51.643 | 37.142 | 0.402 | 1.103 | 3.799 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | False | False | 54.388 | 36.517 | n/a | n/a | 5.071 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 55.229 | 40.164 | 0.382 | 1.029 | 3.682 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.521 | 5.02 | 2.637 | 5.756 | 2.377 | 5.778 |
| vx_err_rms | 21 | 3.835 | 3.682 | 1.987 | 5.861 | 1.138 | 6.015 |
| pitch_abs_max | 21 | 0.2987 | 0.2748 | 0.1824 | 0.4375 | 0.1014 | 0.4567 |
| saturated_frac_worst_joint | 21 | 0.4633 | 0.5065 | 0.1911 | 0.6232 | 0.04646 | 0.6285 |
| energy_J | 21 | 1.394e+04 | 1.235e+04 | 2956 | 2.479e+04 | 940.9 | 2.791e+04 |
| action_score_mean_0_100 | 21 | 56.07 | 55.23 | 51.64 | 62.78 | 50.89 | 71.19 |
| action_score_p10_0_100 | 21 | 42.68 | 40.82 | 35.95 | 52.93 | 35.58 | 63.25 |
| mean_vx_body_mps | 21 | 4.527 | 5.026 | 2.649 | 5.76 | 2.388 | 5.781 |
| max_sustained_forward_2s_mps | 21 | 6.017 | 6.616 | 3.523 | 7.618 | 2.775 | 8.78 |
| cot_abs | 15 | 0.9998 | 1.01 | 0.8463 | 1.142 | 0.8338 | 1.144 |
| cot_positive | 15 | 0.6789 | 0.6844 | 0.5711 | 0.7836 | 0.5696 | 0.8032 |
| cot_signed | 15 | 0.3581 | 0.3584 | 0.2863 | 0.4241 | 0.2735 | 0.4648 |
| finish_cot_abs | 9 | 1.02 | 1.045 | 0.8799 | 1.159 | 0.8647 | 1.214 |
| finish_cot_signed | 9 | 0.3621 | 0.3708 | 0.2832 | 0.4492 | 0.2744 | 0.4943 |
| finish_100m_s | 8 | 20.34 | 20.5 | 17.45 | 23.34 | 17.35 | 24.39 |
| time_to_80pct_command_s | 15 | 3.668 | 3.215 | 1.424 | 7.338 | 0.854 | 15.44 |
| max_command_overspeed_mps | 21 | 0.05762 | 0 | 0 | 0.2802 | 0 | 0.9145 |
