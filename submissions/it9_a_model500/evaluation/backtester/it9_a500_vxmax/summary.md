# Backtest: 20261104T173819Z

- Mode: **nominal**
- Started: 2026-11-04T17:38:19+00:00
- Cases: 15/15 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 15 completed (0.0%; 95% CI 0.0%–20.4%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/15 attempted (execution errors count as failures)
- Instrumented safety passes: 14/15
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 16941; unobserved final actions: 15; invalid-state rows: 0.
- Mean action outcome score: 66.743/100.
- Grades: GOOD 100, WATCH 14589, POOR 2252.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 59.873 | 0.500 |
| Body stability | 87.694 | 0.250 |
| Action smoothness | 8.399 | 0.100 |
| Actuator headroom | 93.620 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 15 | 0.0% | 4.683 m/s | 0.947 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 1 |
| insufficient_progress | 1 |
| safety:self_collision | 1 |
| tracking_tolerance_exceeded | 15 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_dash_3-5_0kg_t001` | completed | 1565132464 | True | False | 66.593 | 59.178 | 0.300 | 0.997 | 0.974 |
| `0002_holdout_dash_3-5_2kg_t001` | completed | 1247065330 | True | False | 68.979 | 62.255 | 0.276 | 0.952 | 0.851 |
| `0003_holdout_dash_3-5_5kg_t001` | completed | 3928868537 | True | False | 69.728 | 64.856 | 0.228 | 0.851 | 0.934 |
| `0004_holdout_dash_4-0_0kg_t001` | completed | 768694755 | True | False | 66.160 | 58.182 | 0.308 | 1.009 | 0.819 |
| `0005_holdout_dash_4-0_2kg_t001` | completed | 2458325655 | True | False | 68.413 | 59.896 | 0.283 | 0.961 | 0.731 |
| `0006_holdout_dash_4-0_5kg_t001` | completed | 869125592 | True | False | 68.907 | 62.549 | 0.237 | 0.862 | 0.856 |
| `0007_holdout_dash_4-5_0kg_t001` | completed | 3177944737 | True | False | 65.453 | 56.708 | 0.315 | 1.017 | 0.766 |
| `0008_holdout_dash_4-5_2kg_t001` | completed | 1646351747 | True | False | 67.397 | 58.986 | 0.291 | 0.972 | 0.732 |
| `0009_holdout_dash_4-5_5kg_t001` | completed | 712282117 | True | False | 67.771 | 60.736 | 0.242 | 0.871 | 0.898 |
| `0010_holdout_dash_5-0_0kg_t001` | completed | 2434092709 | True | False | 64.339 | 55.583 | 0.320 | 1.029 | 0.873 |
| `0011_holdout_dash_5-0_2kg_t001` | completed | 1900291424 | True | False | 66.080 | 57.996 | 0.295 | 0.981 | 0.929 |
| `0012_holdout_dash_5-0_5kg_t001` | completed | 3635717145 | True | False | 66.404 | 59.227 | 0.248 | 0.879 | 1.088 |
| `0013_holdout_dash_5-5_0kg_t001` | completed | 3965967751 | False | False | 63.138 | 54.317 | n/a | n/a | 1.543 |
| `0014_holdout_dash_5-5_2kg_t001` | completed | 3656299254 | True | False | 64.466 | 56.787 | 0.302 | 0.996 | 1.266 |
| `0015_holdout_dash_5-5_5kg_t001` | completed | 3509915926 | True | False | 64.797 | 55.997 | 0.250 | 0.885 | 1.357 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 15 | 4.349 | 4.379 | 4.062 | 4.555 | 4.032 | 4.604 |
| vx_err_rms | 15 | 0.9745 | 0.8978 | 0.7315 | 1.413 | 0.731 | 1.543 |
| pitch_abs_max | 15 | 0.08428 | 0.08244 | 0.06799 | 0.1024 | 0.06785 | 0.1098 |
| saturated_frac_worst_joint | 15 | 0.5379 | 0.5454 | 0.471 | 0.5837 | 0.4679 | 0.5847 |
| energy_J | 15 | 2.275e+04 | 2.326e+04 | 1.91e+04 | 2.493e+04 | 1.114e+04 | 2.632e+04 |
| action_score_mean_0_100 | 15 | 66.57 | 66.4 | 63.98 | 69.2 | 63.14 | 69.73 |
| action_score_p10_0_100 | 15 | 58.88 | 58.99 | 55.2 | 63.24 | 54.32 | 64.86 |
| mean_vx_body_mps | 15 | 4.349 | 4.382 | 4.062 | 4.556 | 4.032 | 4.604 |
| max_sustained_forward_2s_mps | 15 | 4.683 | 4.704 | 4.332 | 4.949 | 4.311 | 4.967 |
| cot_abs | 14 | 0.9472 | 0.9662 | 0.8583 | 1.021 | 0.8507 | 1.029 |
| cot_positive | 14 | 0.6127 | 0.6264 | 0.546 | 0.669 | 0.5395 | 0.6747 |
| cot_signed | 14 | 0.2781 | 0.2866 | 0.2337 | 0.3167 | 0.2283 | 0.3204 |
| finish_cot_abs | 14 | 0.9645 | 0.9787 | 0.8591 | 1.046 | 0.8521 | 1.047 |
| finish_cot_signed | 14 | 0.2832 | 0.2893 | 0.2339 | 0.3215 | 0.2287 | 0.3253 |
| finish_100m_s | 14 | 23.45 | 23.39 | 22.17 | 24.74 | 22.05 | 24.84 |
| time_to_80pct_command_s | 15 | 2.079 | 1.915 | 1.107 | 3.396 | 0.995 | 3.855 |
| max_command_overspeed_mps | 15 | 0.4676 | 0.3583 | 0 | 1.074 | 0 | 1.231 |
