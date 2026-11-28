# Backtest: 20261128T212124Z

- Mode: **nominal**
- Started: 2026-11-28T21:21:24+00:00
- Cases: 6/6 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 6 completed (0.0%; 95% CI 0.0%–39.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/6 attempted (execution errors count as failures)
- Instrumented safety passes: 4/6
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 2621; unobserved final actions: 6; invalid-state rows: 0.
- Mean action outcome score: 59.493/100.
- Grades: GOOD 139, WATCH 1189, POOR 1293.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 41.851 | 0.500 |
| Body stability | 85.085 | 0.250 |
| Action smoothness | 28.839 | 0.100 |
| Actuator headroom | 96.078 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 6 | 16.7% | 5.025 m/s | 0.875 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 4 |
| insufficient_progress | 5 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 2 |
| tracking_tolerance_exceeded | 5 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | False | False | 53.593 | 37.073 | n/a | n/a | 5.514 |
| `0002_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 58.058 | 46.280 | 0.362 | 0.930 | 4.533 |
| `0003_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 61.513 | 47.793 | 0.307 | 0.742 | 4.887 |
| `0004_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | False | False | 51.249 | 37.938 | n/a | n/a | 3.289 |
| `0005_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 71.995 | 63.512 | 0.301 | 0.711 | 0.810 |
| `0006_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 59.502 | 39.455 | 0.405 | 1.118 | 4.026 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 6 | 3.854 | 3.512 | 2.788 | 5.606 | 2.638 | 6.099 |
| vx_err_rms | 6 | 3.843 | 4.28 | 1.43 | 5.357 | 0.8097 | 5.514 |
| pitch_abs_max | 6 | 0.2884 | 0.3155 | 0.2051 | 0.34 | 0.1998 | 0.3406 |
| saturated_frac_worst_joint | 6 | 0.3691 | 0.3979 | 0.1181 | 0.5475 | 0.05624 | 0.5656 |
| energy_J | 6 | 7320 | 8813 | 2845 | 1.004e+04 | 2444 | 1.019e+04 |
| action_score_mean_0_100 | 6 | 59.32 | 58.78 | 51.84 | 69.37 | 51.25 | 72 |
| action_score_p10_0_100 | 6 | 45.34 | 42.87 | 37.29 | 59.58 | 37.07 | 63.51 |
| mean_vx_body_mps | 6 | 3.86 | 3.514 | 2.794 | 5.614 | 2.643 | 6.108 |
| max_sustained_forward_2s_mps | 6 | 5.025 | 4.759 | 3.412 | 7.346 | 3.101 | 8.098 |
| cot_abs | 4 | 0.8753 | 0.8361 | 0.7155 | 1.09 | 0.7109 | 1.118 |
| cot_positive | 4 | 0.6095 | 0.5853 | 0.5086 | 0.7442 | 0.5058 | 0.7615 |
| cot_signed | 4 | 0.3436 | 0.3345 | 0.3016 | 0.3983 | 0.3007 | 0.4047 |
| finish_cot_abs | 1 | 0.7121 | 0.7121 | 0.7121 | 0.7121 | 0.7121 | 0.7121 |
| finish_cot_signed | 1 | 0.3012 | 0.3012 | 0.3012 | 0.3012 | 0.3012 | 0.3012 |
| time_to_80pct_command_s | 2 | 1.861 | 1.861 | 0.9916 | 2.73 | 0.895 | 2.827 |
| max_command_overspeed_mps | 6 | 0.06028 | 0 | 0 | 0.2027 | 0 | 0.2246 |
