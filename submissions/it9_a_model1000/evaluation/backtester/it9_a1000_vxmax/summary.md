# Backtest: 20261104T180153Z

- Mode: **nominal**
- Started: 2026-11-04T18:01:53+00:00
- Cases: 15/15 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 15 completed (0.0%; 95% CI 0.0%–20.4%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/15 attempted (execution errors count as failures)
- Instrumented safety passes: 15/15
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 17892; unobserved final actions: 15; invalid-state rows: 0.
- Mean action outcome score: 66.374/100.
- Grades: GOOD 187, WATCH 15014, POOR 2691.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 59.761 | 0.500 |
| Body stability | 87.631 | 0.250 |
| Action smoothness | 7.551 | 0.100 |
| Actuator headroom | 92.208 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 15 | 0.0% | 4.862 m/s | 0.942 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| tracking_tolerance_exceeded | 15 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_dash_3-5_0kg_t001` | completed | 1565132464 | True | False | 65.439 | 59.496 | 0.290 | 0.970 | 1.191 |
| `0002_holdout_dash_3-5_2kg_t001` | completed | 1247065330 | True | False | 67.235 | 60.955 | 0.267 | 0.918 | 1.040 |
| `0003_holdout_dash_3-5_5kg_t001` | completed | 3928868537 | True | False | 68.304 | 63.723 | 0.226 | 0.818 | 1.094 |
| `0004_holdout_dash_4-0_0kg_t001` | completed | 768694755 | True | False | 65.604 | 57.892 | 0.299 | 0.996 | 0.972 |
| `0005_holdout_dash_4-0_2kg_t001` | completed | 2458325655 | True | False | 67.141 | 59.779 | 0.276 | 0.940 | 0.858 |
| `0006_holdout_dash_4-0_5kg_t001` | completed | 869125592 | True | False | 68.603 | 62.573 | 0.237 | 0.838 | 0.969 |
| `0007_holdout_dash_4-5_0kg_t001` | completed | 3177944737 | True | False | 65.349 | 56.646 | 0.308 | 1.021 | 0.806 |
| `0008_holdout_dash_4-5_2kg_t001` | completed | 1646351747 | True | False | 66.812 | 58.130 | 0.285 | 0.961 | 0.732 |
| `0009_holdout_dash_4-5_5kg_t001` | completed | 712282117 | True | False | 68.318 | 61.725 | 0.246 | 0.857 | 0.914 |
| `0010_holdout_dash_5-0_0kg_t001` | completed | 2434092709 | True | False | 64.617 | 55.359 | 0.315 | 1.037 | 0.830 |
| `0011_holdout_dash_5-0_2kg_t001` | completed | 1900291424 | True | False | 66.316 | 56.315 | 0.296 | 0.984 | 0.886 |
| `0012_holdout_dash_5-0_5kg_t001` | completed | 3635717145 | True | False | 67.286 | 59.636 | 0.254 | 0.868 | 1.039 |
| `0013_holdout_dash_5-5_0kg_t001` | completed | 3965967751 | True | False | 63.456 | 54.154 | 0.321 | 1.055 | 1.067 |
| `0014_holdout_dash_5-5_2kg_t001` | completed | 3656299254 | True | False | 64.804 | 55.319 | 0.299 | 0.995 | 1.185 |
| `0015_holdout_dash_5-5_5kg_t001` | completed | 3509915926 | True | False | 66.088 | 57.713 | 0.258 | 0.877 | 1.298 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 15 | 4.537 | 4.565 | 4.284 | 4.757 | 4.223 | 4.776 |
| vx_err_rms | 15 | 0.992 | 0.9724 | 0.7837 | 1.223 | 0.7316 | 1.298 |
| pitch_abs_max | 15 | 0.1179 | 0.1177 | 0.0982 | 0.1373 | 0.09243 | 0.1458 |
| saturated_frac_worst_joint | 15 | 0.6232 | 0.6265 | 0.5258 | 0.7118 | 0.5051 | 0.7123 |
| energy_J | 15 | 2.47e+04 | 2.484e+04 | 2.26e+04 | 2.732e+04 | 2.246e+04 | 2.737e+04 |
| action_score_mean_0_100 | 15 | 66.36 | 66.32 | 64.27 | 68.4 | 63.46 | 68.6 |
| action_score_p10_0_100 | 15 | 58.63 | 58.13 | 54.97 | 62.92 | 54.15 | 63.72 |
| mean_vx_body_mps | 15 | 4.537 | 4.565 | 4.284 | 4.757 | 4.223 | 4.775 |
| max_sustained_forward_2s_mps | 15 | 4.862 | 4.862 | 4.56 | 5.088 | 4.546 | 5.089 |
| cot_abs | 15 | 0.9423 | 0.9611 | 0.8323 | 1.043 | 0.8182 | 1.055 |
| cot_positive | 15 | 0.6103 | 0.6229 | 0.5329 | 0.6797 | 0.522 | 0.6881 |
| cot_signed | 15 | 0.2784 | 0.2847 | 0.2336 | 0.3167 | 0.2259 | 0.3208 |
| finish_cot_abs | 15 | 1.021 | 1.04 | 0.8522 | 1.182 | 0.8344 | 1.236 |
| finish_cot_signed | 15 | 0.3019 | 0.311 | 0.2392 | 0.3591 | 0.2304 | 0.3757 |
| finish_100m_s | 15 | 23.87 | 23.37 | 22.6 | 26.09 | 22.47 | 26.7 |
| time_to_80pct_command_s | 15 | 1.978 | 1.85 | 1.074 | 3.137 | 0.98 | 3.55 |
| max_command_overspeed_mps | 15 | 0.5913 | 0.5148 | 0 | 1.276 | 0 | 1.42 |
