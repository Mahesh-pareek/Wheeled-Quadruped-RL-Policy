# Backtest: 20261128T212509Z

- Mode: **nominal**
- Started: 2026-11-28T21:25:09+00:00
- Cases: 6/6 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 6 completed (0.0%; 95% CI 0.0%–39.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/6 attempted (execution errors count as failures)
- Instrumented safety passes: 6/6
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 3098; unobserved final actions: 6; invalid-state rows: 0.
- Mean action outcome score: 60.240/100.
- Grades: GOOD 223, WATCH 1041, POOR 1834.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 42.269 | 0.500 |
| Body stability | 86.523 | 0.250 |
| Action smoothness | 26.322 | 0.100 |
| Actuator headroom | 98.953 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 6 | 16.7% | 5.358 m/s | 0.860 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 4 |
| insufficient_progress | 5 |
| terrain_coverage_exit | 4 |
| tracking_tolerance_exceeded | 5 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 57.910 | 51.530 | 0.297 | 0.915 | 4.147 |
| `0002_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 56.909 | 50.463 | 0.305 | 0.941 | 4.299 |
| `0003_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 59.815 | 54.156 | 0.269 | 0.771 | 4.332 |
| `0004_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 55.332 | 46.075 | 0.273 | 0.772 | 3.185 |
| `0005_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 71.438 | 59.025 | 0.566 | 0.779 | 0.812 |
| `0006_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 63.827 | 44.956 | 0.310 | 0.982 | 3.725 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 6 | 4.138 | 4.401 | 2.847 | 5.363 | 2.792 | 5.618 |
| vx_err_rms | 6 | 3.417 | 3.936 | 1.405 | 4.323 | 0.812 | 4.332 |
| pitch_abs_max | 6 | 0.1682 | 0.1627 | 0.1402 | 0.202 | 0.1365 | 0.2061 |
| saturated_frac_worst_joint | 6 | 0.2294 | 0.1959 | 0.1294 | 0.3817 | 0.1097 | 0.4201 |
| energy_J | 6 | 8649 | 9658 | 4160 | 1.092e+04 | 2652 | 1.121e+04 |
| action_score_mean_0_100 | 6 | 60.87 | 58.86 | 55.73 | 69.53 | 55.33 | 71.44 |
| action_score_p10_0_100 | 6 | 51.03 | 51 | 45.24 | 57.81 | 44.96 | 59.03 |
| mean_vx_body_mps | 6 | 4.142 | 4.405 | 2.852 | 5.369 | 2.798 | 5.625 |
| max_sustained_forward_2s_mps | 6 | 5.358 | 5.531 | 3.848 | 6.391 | 3.334 | 6.602 |
| cot_abs | 6 | 0.86 | 0.8473 | 0.7711 | 0.9716 | 0.7709 | 0.9817 |
| cot_positive | 6 | 0.5984 | 0.6146 | 0.5205 | 0.666 | 0.5198 | 0.6726 |
| cot_signed | 6 | 0.3367 | 0.301 | 0.2699 | 0.502 | 0.2688 | 0.5659 |
| finish_cot_abs | 1 | 0.7819 | 0.7819 | 0.7819 | 0.7819 | 0.7819 | 0.7819 |
| finish_cot_signed | 1 | 0.5678 | 0.5678 | 0.5678 | 0.5678 | 0.5678 | 0.5678 |
| time_to_80pct_command_s | 2 | 3.12 | 3.12 | 0.8588 | 5.382 | 0.6075 | 5.633 |
| max_command_overspeed_mps | 6 | 0.1326 | 0 | 0 | 0.5966 | 0 | 0.7954 |
