# Backtest: 20261104T171658Z

- Mode: **nominal**
- Started: 2026-11-04T17:16:58+00:00
- Cases: 10/10 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 10 completed (0.0%; 95% CI 0.0%–27.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/10 attempted (execution errors count as failures)
- Instrumented safety passes: 10/10
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6401; unobserved final actions: 10; invalid-state rows: 0.
- Mean action outcome score: 65.877/100.
- Grades: GOOD 221, WATCH 4885, POOR 1295.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 56.633 | 0.500 |
| Body stability | 87.344 | 0.250 |
| Action smoothness | 14.294 | 0.100 |
| Actuator headroom | 95.301 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| jerk | 3 | 0.0% | 4.551 m/s | 1.111 |
| payload | 3 | 0.0% | 4.359 m/s | 0.943 |
| terrain | 4 | 0.0% | 3.028 m/s | 0.990 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|
| rough | fail | 0 / 1 | 0.0% | 0.0%–79.3% |
| slope | fail | 0 / 2 | 0.0% | 0.0%–65.8% |
| uneven | fail | 0 / 1 | 0.0% | 0.0%–79.3% |

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| terrain_coverage_exit | 2 |
| tracking_tolerance_exceeded | 10 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_bt_terrain_uneven_holdout_s731_2_0kg_t001` | completed | 3711727052 | True | False | 68.643 | 59.916 | 0.241 | 0.851 | 0.724 |
| `0002_bt_competition_rough_long_holdout_2_2kg_t001` | completed | 469643935 | True | False | 71.709 | 62.938 | 0.262 | 0.986 | 0.483 |
| `0003_bt_competition_slope_up_12_3_2kg_t001` | completed | 1901056188 | True | False | 56.363 | 43.221 | 0.370 | 1.139 | 1.272 |
| `0004_bt_slope_grass_up_12p0_2-5_5kg_t001` | completed | 3887437895 | True | False | 62.551 | 52.070 | 0.386 | 0.985 | 0.787 |
| `0005_bt_payload_5kg_asym_3-5_t001` | completed | 3652113517 | True | False | 66.779 | 61.529 | 0.278 | 0.949 | 0.797 |
| `0006_bt_payload_5kg_highcom_5_t001` | completed | 3304333474 | True | False | 67.611 | 59.470 | 0.274 | 0.962 | 1.363 |
| `0007_bt_payload_5kg_grip_drop_4-5_t001` | completed | 3097303066 | True | False | 69.891 | 61.137 | 0.260 | 0.918 | 1.004 |
| `0008_bt_push_lateral_3-5_2kg_t001` | completed | 1363158044 | True | False | 66.096 | 57.285 | 0.307 | 1.008 | 0.999 |
| `0009_bt_push_frontal_4_0kg_t001` | completed | 4009775163 | True | False | 65.361 | 55.891 | 0.361 | 1.134 | 0.936 |
| `0010_bt_cmd_sprint_stop_sprint_2kg_t001` | completed | 1762789896 | True | False | 66.798 | 54.630 | 0.371 | 1.191 | 1.782 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 10 | 3.167 | 3.384 | 2.09 | 4.011 | 2.036 | 4.04 |
| vx_err_rms | 10 | 1.015 | 0.9675 | 0.5914 | 1.594 | 0.4827 | 1.782 |
| pitch_abs_max | 10 | 0.1379 | 0.1025 | 0.08487 | 0.2551 | 0.08154 | 0.2609 |
| saturated_frac_worst_joint | 10 | 0.4258 | 0.4738 | 0.1927 | 0.5374 | 0.1862 | 0.5411 |
| energy_J | 10 | 1.052e+04 | 1.144e+04 | 3904 | 1.568e+04 | 3772 | 1.577e+04 |
| action_score_mean_0_100 | 10 | 66.18 | 66.79 | 59.15 | 70.89 | 56.36 | 71.71 |
| action_score_p10_0_100 | 10 | 56.81 | 58.38 | 47.2 | 62.3 | 43.22 | 62.94 |
| mean_vx_body_mps | 10 | 3.168 | 3.386 | 2.091 | 4.013 | 2.037 | 4.043 |
| max_sustained_forward_2s_mps | 10 | 3.884 | 4.274 | 2.546 | 4.615 | 2.381 | 4.652 |
| cot_abs | 10 | 1.012 | 0.9855 | 0.8807 | 1.168 | 0.8505 | 1.191 |
| cot_positive | 10 | 0.6616 | 0.641 | 0.5651 | 0.7691 | 0.5457 | 0.7813 |
| cot_signed | 10 | 0.311 | 0.2926 | 0.2495 | 0.3791 | 0.2408 | 0.3855 |
| time_to_80pct_command_s | 10 | 2.571 | 1.885 | 0.7463 | 6.211 | 0.6 | 7.39 |
| max_command_overspeed_mps | 10 | 0.6819 | 0.7561 | 0 | 1.33 | 0 | 1.497 |
