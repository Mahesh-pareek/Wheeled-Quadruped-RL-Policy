# Backtest: 20261128T212432Z

- Mode: **nominal**
- Started: 2026-11-28T21:24:32+00:00
- Cases: 6/6 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 6 completed (0.0%; 95% CI 0.0%–39.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/6 attempted (execution errors count as failures)
- Instrumented safety passes: 6/6
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 3034; unobserved final actions: 6; invalid-state rows: 0.
- Mean action outcome score: 60.100/100.
- Grades: GOOD 226, WATCH 951, POOR 1857.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 41.943 | 0.500 |
| Body stability | 86.415 | 0.250 |
| Action smoothness | 26.737 | 0.100 |
| Actuator headroom | 99.005 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 6 | 16.7% | 5.516 m/s | 0.841 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 4 |
| insufficient_progress | 4 |
| terrain_coverage_exit | 4 |
| tracking_tolerance_exceeded | 5 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 56.486 | 49.275 | 0.300 | 0.896 | 4.064 |
| `0002_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 55.980 | 48.872 | 0.305 | 0.897 | 4.263 |
| `0003_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 57.716 | 51.376 | 0.265 | 0.751 | 4.271 |
| `0004_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 57.245 | 46.785 | 0.294 | 0.781 | 3.351 |
| `0005_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 72.162 | 59.758 | 0.560 | 0.769 | 0.803 |
| `0006_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 64.611 | 45.403 | 0.310 | 0.950 | 3.656 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 6 | 4.176 | 4.464 | 2.882 | 5.302 | 2.806 | 5.497 |
| vx_err_rms | 6 | 3.401 | 3.86 | 1.44 | 4.269 | 0.8033 | 4.271 |
| pitch_abs_max | 6 | 0.1638 | 0.1615 | 0.1469 | 0.186 | 0.1459 | 0.1902 |
| saturated_frac_worst_joint | 6 | 0.234 | 0.1884 | 0.1239 | 0.4264 | 0.108 | 0.479 |
| energy_J | 6 | 8351 | 9181 | 4135 | 1.059e+04 | 2620 | 1.096e+04 |
| action_score_mean_0_100 | 6 | 60.7 | 57.48 | 56.11 | 70.27 | 55.98 | 72.16 |
| action_score_p10_0_100 | 6 | 50.24 | 49.07 | 45.75 | 57.66 | 45.4 | 59.76 |
| mean_vx_body_mps | 6 | 4.181 | 4.469 | 2.886 | 5.309 | 2.812 | 5.504 |
| max_sustained_forward_2s_mps | 6 | 5.516 | 5.743 | 3.862 | 6.649 | 3.359 | 6.859 |
| cot_abs | 6 | 0.8407 | 0.8386 | 0.7555 | 0.9369 | 0.7508 | 0.9503 |
| cot_positive | 6 | 0.5898 | 0.5993 | 0.5154 | 0.656 | 0.508 | 0.6646 |
| cot_signed | 6 | 0.339 | 0.3023 | 0.2723 | 0.4974 | 0.2651 | 0.5598 |
| finish_cot_abs | 1 | 0.7721 | 0.7721 | 0.7721 | 0.7721 | 0.7721 | 0.7721 |
| finish_cot_signed | 1 | 0.5617 | 0.5617 | 0.5617 | 0.5617 | 0.5617 | 0.5617 |
| time_to_80pct_command_s | 2 | 3.241 | 3.241 | 0.8618 | 5.62 | 0.5975 | 5.884 |
| max_command_overspeed_mps | 6 | 0.135 | 0 | 0 | 0.6073 | 0 | 0.8097 |
