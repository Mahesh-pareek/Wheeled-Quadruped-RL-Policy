# Backtest: 20261104T192312Z

- Mode: **nominal**
- Started: 2026-11-04T19:23:12+00:00
- Cases: 15/15 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 15 completed (0.0%; 95% CI 0.0%–20.4%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/15 attempted (execution errors count as failures)
- Instrumented safety passes: 15/15
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 18309; unobserved final actions: 15; invalid-state rows: 0.
- Mean action outcome score: 69.715/100.
- Grades: GOOD 1436, WATCH 15097, POOR 1776.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 65.639 | 0.500 |
| Body stability | 87.374 | 0.250 |
| Action smoothness | 8.894 | 0.100 |
| Actuator headroom | 94.418 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 15 | 0.0% | 4.406 m/s | 0.942 |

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
| `0001_holdout_dash_3-5_0kg_t001` | completed | 1565132464 | True | False | 68.584 | 59.974 | 0.285 | 0.985 | 0.797 |
| `0002_holdout_dash_3-5_2kg_t001` | completed | 1247065330 | True | False | 70.356 | 61.862 | 0.261 | 0.943 | 0.656 |
| `0003_holdout_dash_3-5_5kg_t001` | completed | 3928868537 | True | False | 73.657 | 66.857 | 0.215 | 0.822 | 0.714 |
| `0004_holdout_dash_4-0_0kg_t001` | completed | 768694755 | True | False | 68.497 | 58.162 | 0.294 | 1.001 | 0.691 |
| `0005_holdout_dash_4-0_2kg_t001` | completed | 2458325655 | True | False | 70.061 | 60.562 | 0.270 | 0.955 | 0.615 |
| `0006_holdout_dash_4-0_5kg_t001` | completed | 869125592 | True | False | 72.769 | 64.077 | 0.224 | 0.842 | 0.717 |
| `0007_holdout_dash_4-5_0kg_t001` | completed | 3177944737 | True | False | 68.308 | 57.261 | 0.299 | 1.016 | 0.718 |
| `0008_holdout_dash_4-5_2kg_t001` | completed | 1646351747 | True | False | 69.644 | 59.540 | 0.275 | 0.962 | 0.723 |
| `0009_holdout_dash_4-5_5kg_t001` | completed | 712282117 | True | False | 71.708 | 62.411 | 0.230 | 0.855 | 0.871 |
| `0010_holdout_dash_5-0_0kg_t001` | completed | 2434092709 | True | False | 67.781 | 57.294 | 0.303 | 1.027 | 0.934 |
| `0011_holdout_dash_5-0_2kg_t001` | completed | 1900291424 | True | False | 69.140 | 59.692 | 0.279 | 0.973 | 1.010 |
| `0012_holdout_dash_5-0_5kg_t001` | completed | 3635717145 | True | False | 70.297 | 61.341 | 0.233 | 0.865 | 1.162 |
| `0013_holdout_dash_5-5_0kg_t001` | completed | 3965967751 | True | False | 66.725 | 57.215 | 0.306 | 1.036 | 1.279 |
| `0014_holdout_dash_5-5_2kg_t001` | completed | 3656299254 | True | False | 67.986 | 59.797 | 0.281 | 0.978 | 1.377 |
| `0015_holdout_dash_5-5_5kg_t001` | completed | 3509915926 | True | False | 69.168 | 61.084 | 0.236 | 0.869 | 1.518 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 15 | 4.151 | 4.181 | 3.841 | 4.407 | 3.787 | 4.447 |
| vx_err_rms | 15 | 0.9188 | 0.7969 | 0.6435 | 1.419 | 0.6151 | 1.518 |
| pitch_abs_max | 15 | 0.08316 | 0.08217 | 0.06681 | 0.102 | 0.0617 | 0.1157 |
| saturated_frac_worst_joint | 15 | 0.5007 | 0.5173 | 0.3875 | 0.6061 | 0.3702 | 0.6136 |
| energy_J | 15 | 2.314e+04 | 2.311e+04 | 2.221e+04 | 2.393e+04 | 2.207e+04 | 2.403e+04 |
| action_score_mean_0_100 | 15 | 69.65 | 69.17 | 67.46 | 73.04 | 66.73 | 73.66 |
| action_score_p10_0_100 | 15 | 60.48 | 59.97 | 57.25 | 64.91 | 57.21 | 66.86 |
| mean_vx_body_mps | 15 | 4.15 | 4.18 | 3.84 | 4.407 | 3.786 | 4.447 |
| max_sustained_forward_2s_mps | 15 | 4.406 | 4.443 | 4.046 | 4.676 | 4.036 | 4.709 |
| cot_abs | 15 | 0.942 | 0.9616 | 0.836 | 1.03 | 0.8223 | 1.036 |
| cot_positive | 15 | 0.604 | 0.6182 | 0.5286 | 0.667 | 0.5185 | 0.6712 |
| cot_signed | 15 | 0.266 | 0.2749 | 0.2213 | 0.3039 | 0.2147 | 0.3063 |
| finish_cot_abs | 15 | 0.9529 | 0.9789 | 0.8428 | 1.038 | 0.8273 | 1.04 |
| finish_cot_signed | 15 | 0.2691 | 0.2798 | 0.2231 | 0.3062 | 0.216 | 0.3074 |
| finish_100m_s | 15 | 24.42 | 24.35 | 22.86 | 26.33 | 22.57 | 26.57 |
| time_to_80pct_command_s | 15 | 2.207 | 1.955 | 1.054 | 3.812 | 1.03 | 4.575 |
| max_command_overspeed_mps | 15 | 0.2841 | 0.1169 | 0 | 0.7795 | 0 | 0.9153 |
