# Backtest: 20261104T141139Z

- Mode: **nominal**
- Started: 2026-11-04T14:11:39+00:00
- Cases: 15/15 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 15 completed (0.0%; 95% CI 0.0%–20.4%)

- Commands outside deploy.yaml bounds: 15; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/15 attempted (execution errors count as failures)
- Instrumented safety passes: 15/15
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 74985; unobserved final actions: 15; invalid-state rows: 0.
- Mean action outcome score: 70.305/100.
- Grades: GOOD 7082, WATCH 60390, POOR 7513.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 66.599 | 0.500 |
| Body stability | 87.750 | 0.250 |
| Action smoothness | 9.177 | 0.100 |
| Actuator headroom | 94.338 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 15 | 0.0% | 4.334 m/s | 0.887 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 15 |
| insufficient_progress | 15 |
| tracking_tolerance_exceeded | 15 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_dash_3-5_0kg_t001` | completed | 1565132464 | True | False | 70.002 | 57.608 | 0.251 | 0.948 | 0.491 |
| `0002_holdout_dash_3-5_2kg_t001` | completed | 1247065330 | True | False | 72.932 | 61.955 | 0.232 | 0.901 | 0.360 |
| `0003_holdout_dash_3-5_5kg_t001` | completed | 3928868537 | True | False | 72.160 | 62.654 | 0.186 | 0.764 | 0.547 |
| `0004_holdout_dash_4-0_0kg_t001` | completed | 768694755 | True | False | 67.794 | 55.603 | 0.265 | 0.981 | 0.330 |
| `0005_holdout_dash_4-0_2kg_t001` | completed | 2458325655 | True | False | 72.254 | 60.397 | 0.237 | 0.908 | 0.320 |
| `0006_holdout_dash_4-0_5kg_t001` | completed | 869125592 | True | False | 73.585 | 64.995 | 0.192 | 0.774 | 0.436 |
| `0007_holdout_dash_4-5_0kg_t001` | completed | 3177944737 | True | False | 68.774 | 57.681 | 0.263 | 0.965 | 0.410 |
| `0008_holdout_dash_4-5_2kg_t001` | completed | 1646351747 | True | False | 70.880 | 60.624 | 0.241 | 0.915 | 0.458 |
| `0009_holdout_dash_4-5_5kg_t001` | completed | 712282117 | True | False | 72.561 | 64.387 | 0.196 | 0.785 | 0.462 |
| `0010_holdout_dash_5-0_0kg_t001` | completed | 2434092709 | True | False | 68.219 | 58.624 | 0.264 | 0.968 | 0.647 |
| `0011_holdout_dash_5-0_2kg_t001` | completed | 1900291424 | True | False | 69.501 | 60.076 | 0.243 | 0.917 | 0.751 |
| `0012_holdout_dash_5-0_5kg_t001` | completed | 3635717145 | True | False | 71.153 | 63.249 | 0.199 | 0.795 | 0.740 |
| `0013_holdout_dash_5-5_0kg_t001` | completed | 3965967751 | True | False | 67.532 | 57.744 | 0.263 | 0.971 | 1.003 |
| `0014_holdout_dash_5-5_2kg_t001` | completed | 3656299254 | True | False | 68.778 | 60.482 | 0.244 | 0.917 | 1.106 |
| `0015_holdout_dash_5-5_5kg_t001` | completed | 3509915926 | True | False | 68.456 | 60.053 | 0.201 | 0.802 | 1.150 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 15 | 4.215 | 4.29 | 3.838 | 4.5 | 3.722 | 4.573 |
| vx_err_rms | 15 | 0.6141 | 0.4915 | 0.3269 | 1.119 | 0.3201 | 1.15 |
| pitch_abs_max | 15 | 0.1108 | 0.1108 | 0.09928 | 0.1222 | 0.09321 | 0.1281 |
| saturated_frac_worst_joint | 15 | 0.5792 | 0.5999 | 0.4875 | 0.617 | 0.4814 | 0.6204 |
| energy_J | 15 | 9.064e+04 | 9.178e+04 | 8.045e+04 | 9.873e+04 | 8.036e+04 | 9.881e+04 |
| action_score_mean_0_100 | 15 | 70.31 | 70 | 67.72 | 73.13 | 67.53 | 73.58 |
| action_score_p10_0_100 | 15 | 60.41 | 60.4 | 57.01 | 64.57 | 55.6 | 65 |
| mean_vx_body_mps | 15 | 4.213 | 4.288 | 3.837 | 4.499 | 3.72 | 4.572 |
| max_sustained_forward_2s_mps | 15 | 4.334 | 4.43 | 3.942 | 4.616 | 3.799 | 4.698 |
| cot_abs | 15 | 0.8874 | 0.9147 | 0.7714 | 0.9743 | 0.7643 | 0.9814 |
| cot_positive | 15 | 0.5596 | 0.578 | 0.4807 | 0.6189 | 0.475 | 0.623 |
| cot_signed | 15 | 0.2318 | 0.2414 | 0.1901 | 0.264 | 0.1856 | 0.2647 |
| time_to_80pct_command_s | 15 | 2.56 | 2.23 | 1.308 | 4.507 | 1.235 | 5.655 |
| max_command_overspeed_mps | 15 | 0.2131 | 0.1341 | 0 | 0.6658 | 0 | 0.6833 |
