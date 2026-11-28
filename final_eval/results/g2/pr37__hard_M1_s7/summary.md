# Backtest: 20261128T211306Z

- Mode: **nominal**
- Started: 2026-11-28T21:13:06+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 17/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14499; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.115/100.
- Grades: GOOD 21, WATCH 5382, POOR 9096.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 37.396 | 0.500 |
| Body stability | 82.426 | 0.250 |
| Action smoothness | 23.508 | 0.100 |
| Actuator headroom | 96.399 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.946 m/s | 0.776 |
| speed_terrain | 19 | 5.3% | 5.679 m/s | 0.862 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 8 |
| safety:self_collision | 4 |
| terrain_coverage_exit | 7 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 4 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 55.545 | 44.546 | 0.426 | 0.857 | 3.816 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 57.222 | 46.205 | 0.305 | 0.694 | 3.509 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 58.083 | 45.999 | 0.371 | 0.822 | 4.356 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | False | False | 53.839 | 39.961 | n/a | n/a | 4.107 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 58.040 | 45.003 | 0.349 | 0.793 | 4.110 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 56.315 | 46.692 | 0.295 | 0.684 | 3.404 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 57.034 | 45.713 | 0.377 | 0.858 | 4.149 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 55.907 | 46.034 | 0.375 | 0.868 | 4.210 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 58.619 | 50.360 | 0.376 | 0.841 | 4.944 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 57.084 | 44.435 | 0.395 | 0.905 | 3.765 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | False | False | 55.268 | 44.193 | n/a | n/a | 3.803 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 55.599 | 44.792 | 0.378 | 0.992 | 3.538 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 56.325 | 44.907 | 0.428 | 0.866 | 3.810 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 68.353 | 55.926 | 0.577 | 0.814 | 0.848 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 61.448 | 49.764 | 0.589 | 0.970 | 2.063 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 54.264 | 42.567 | 0.288 | 0.763 | 3.339 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 55.060 | 45.024 | 0.541 | 0.976 | 4.357 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 52.442 | 42.420 | 0.360 | 0.924 | 3.697 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | False | False | 57.962 | 45.198 | n/a | n/a | 4.200 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | False | False | 53.604 | 42.632 | n/a | n/a | 4.847 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 57.642 | 45.394 | 0.388 | 0.857 | 4.064 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.512 | 4.632 | 3.254 | 5.246 | 2.813 | 5.342 |
| vx_err_rms | 21 | 3.759 | 3.816 | 2.063 | 4.847 | 0.8476 | 4.944 |
| pitch_abs_max | 21 | 0.2953 | 0.2681 | 0.1658 | 0.4434 | 0.1599 | 0.5081 |
| saturated_frac_worst_joint | 21 | 0.811 | 0.7726 | 0.6513 | 0.9793 | 0.6506 | 0.9837 |
| energy_J | 21 | 1.318e+04 | 1.098e+04 | 3304 | 2.357e+04 | 2748 | 2.372e+04 |
| action_score_mean_0_100 | 21 | 56.94 | 56.32 | 53.6 | 61.45 | 52.44 | 68.35 |
| action_score_p10_0_100 | 21 | 45.61 | 45.02 | 42.42 | 50.36 | 39.96 | 55.93 |
| mean_vx_body_mps | 21 | 4.517 | 4.638 | 3.263 | 5.25 | 2.818 | 5.345 |
| max_sustained_forward_2s_mps | 21 | 5.704 | 5.945 | 3.969 | 6.592 | 3.408 | 6.971 |
| cot_abs | 17 | 0.8521 | 0.8575 | 0.6924 | 0.9793 | 0.6843 | 0.9922 |
| cot_positive | 17 | 0.6266 | 0.6228 | 0.4978 | 0.7628 | 0.4898 | 0.7797 |
| cot_signed | 17 | 0.4011 | 0.3772 | 0.294 | 0.5796 | 0.2885 | 0.5893 |
| finish_cot_abs | 9 | 0.8976 | 0.8868 | 0.7224 | 1.033 | 0.6933 | 1.038 |
| finish_cot_signed | 9 | 0.4436 | 0.4363 | 0.2957 | 0.5837 | 0.2895 | 0.5889 |
| finish_100m_s | 7 | 21.29 | 21.43 | 18.94 | 24.4 | 18.78 | 25.28 |
| time_to_80pct_command_s | 9 | 4.771 | 4.297 | 1.6 | 8.778 | 0.5455 | 9.924 |
| max_command_overspeed_mps | 21 | 0.05659 | 0 | 0 | 0.4029 | 0 | 0.7854 |
