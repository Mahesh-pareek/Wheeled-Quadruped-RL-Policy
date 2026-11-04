# Backtest: 20261104T173750Z

- Mode: **nominal**
- Started: 2026-11-04T17:37:50+00:00
- Cases: 10/10 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 10 completed (0.0%; 95% CI 0.0%–27.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/10 attempted (execution errors count as failures)
- Instrumented safety passes: 10/10
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6401; unobserved final actions: 10; invalid-state rows: 0.
- Mean action outcome score: 66.817/100.
- Grades: GOOD 266, WATCH 4853, POOR 1282.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 57.503 | 0.500 |
| Body stability | 88.976 | 0.250 |
| Action smoothness | 14.865 | 0.100 |
| Actuator headroom | 95.567 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| jerk | 3 | 0.0% | 4.475 m/s | 1.075 |
| payload | 3 | 0.0% | 4.394 m/s | 0.936 |
| terrain | 4 | 0.0% | 3.121 m/s | 0.991 |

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
| `0001_bt_terrain_uneven_holdout_s731_2_0kg_t001` | completed | 3711727052 | True | False | 69.140 | 60.391 | 0.252 | 0.896 | 0.584 |
| `0002_bt_competition_rough_long_holdout_2_2kg_t001` | completed | 469643935 | True | False | 71.065 | 61.512 | 0.256 | 0.958 | 0.502 |
| `0003_bt_competition_slope_up_12_3_2kg_t001` | completed | 1901056188 | True | False | 55.575 | 41.447 | 0.367 | 1.112 | 1.212 |
| `0004_bt_slope_grass_up_12p0_2-5_5kg_t001` | completed | 3887437895 | True | False | 62.076 | 49.764 | 0.368 | 0.999 | 0.699 |
| `0005_bt_payload_5kg_asym_3-5_t001` | completed | 3652113517 | True | False | 69.701 | 60.276 | 0.263 | 0.948 | 0.734 |
| `0006_bt_payload_5kg_highcom_5_t001` | completed | 3304333474 | True | False | 68.041 | 60.458 | 0.264 | 0.951 | 1.280 |
| `0007_bt_payload_5kg_grip_drop_4-5_t001` | completed | 3097303066 | True | False | 70.564 | 62.866 | 0.250 | 0.908 | 0.968 |
| `0008_bt_push_lateral_3-5_2kg_t001` | completed | 1363158044 | True | False | 68.595 | 59.876 | 0.291 | 0.989 | 0.901 |
| `0009_bt_push_frontal_4_0kg_t001` | completed | 4009775163 | True | False | 66.924 | 57.378 | 0.343 | 1.076 | 0.890 |
| `0010_bt_cmd_sprint_stop_sprint_2kg_t001` | completed | 1762789896 | True | False | 68.714 | 55.448 | 0.356 | 1.159 | 1.762 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 10 | 3.209 | 3.351 | 2.232 | 4.052 | 2.211 | 4.053 |
| vx_err_rms | 10 | 0.9531 | 0.8957 | 0.5388 | 1.545 | 0.5017 | 1.762 |
| pitch_abs_max | 10 | 0.1248 | 0.1033 | 0.07481 | 0.245 | 0.07213 | 0.2676 |
| saturated_frac_worst_joint | 10 | 0.4105 | 0.4539 | 0.1836 | 0.5307 | 0.1823 | 0.535 |
| energy_J | 10 | 1.052e+04 | 1.105e+04 | 3918 | 1.559e+04 | 3610 | 1.587e+04 |
| action_score_mean_0_100 | 10 | 67.04 | 68.65 | 58.5 | 70.84 | 55.58 | 71.07 |
| action_score_p10_0_100 | 10 | 56.94 | 60.08 | 45.19 | 62.26 | 41.45 | 62.87 |
| mean_vx_body_mps | 10 | 3.211 | 3.353 | 2.233 | 4.053 | 2.213 | 4.054 |
| max_sustained_forward_2s_mps | 10 | 3.909 | 4.355 | 2.508 | 4.613 | 2.418 | 4.635 |
| cot_abs | 10 | 0.9995 | 0.9734 | 0.901 | 1.138 | 0.8955 | 1.159 |
| cot_positive | 10 | 0.6503 | 0.6237 | 0.5761 | 0.7495 | 0.574 | 0.7577 |
| cot_signed | 10 | 0.3011 | 0.2776 | 0.2509 | 0.3677 | 0.2497 | 0.3682 |
| time_to_80pct_command_s | 10 | 2.078 | 1.7 | 0.5263 | 4.872 | 0.515 | 6.67 |
| max_command_overspeed_mps | 10 | 0.7043 | 0.7786 | 0 | 1.492 | 0 | 1.917 |
