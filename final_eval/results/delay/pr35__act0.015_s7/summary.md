# Backtest: 20261128T212330Z

- Mode: **nominal**
- Started: 2026-11-28T21:23:30+00:00
- Cases: 6/6 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 6 completed (0.0%; 95% CI 0.0%–39.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/6 attempted (execution errors count as failures)
- Instrumented safety passes: 5/6
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 3054; unobserved final actions: 6; invalid-state rows: 0.
- Mean action outcome score: 56.700/100.
- Grades: GOOD 7, WATCH 1245, POOR 1802.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 37.753 | 0.500 |
| Body stability | 83.786 | 0.250 |
| Action smoothness | 24.472 | 0.100 |
| Actuator headroom | 96.196 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 6 | 0.0% | 5.180 m/s | 0.887 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 4 |
| insufficient_progress | 5 |
| safety:self_collision | 1 |
| terrain_coverage_exit | 4 |
| tracking_tolerance_exceeded | 6 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | False | False | 54.752 | 38.406 | n/a | n/a | 4.730 |
| `0002_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 55.331 | 45.654 | 0.325 | 0.838 | 4.426 |
| `0003_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 56.861 | 40.994 | 0.308 | 0.869 | 4.419 |
| `0004_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 56.066 | 43.038 | 0.354 | 0.955 | 3.879 |
| `0005_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | False | 69.596 | 58.629 | 0.301 | 0.719 | 0.802 |
| `0006_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 53.908 | 38.404 | 0.381 | 1.052 | 4.693 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 6 | 4.029 | 4.155 | 3.035 | 4.72 | 2.716 | 4.864 |
| vx_err_rms | 6 | 3.825 | 4.422 | 1.571 | 4.721 | 0.8019 | 4.73 |
| pitch_abs_max | 6 | 0.3198 | 0.2916 | 0.1859 | 0.5219 | 0.1764 | 0.5715 |
| saturated_frac_worst_joint | 6 | 0.3766 | 0.4115 | 0.1148 | 0.569 | 0.04537 | 0.6039 |
| energy_J | 6 | 8926 | 9101 | 3649 | 1.325e+04 | 2459 | 1.365e+04 |
| action_score_mean_0_100 | 6 | 57.75 | 55.7 | 54.12 | 66.41 | 53.91 | 69.6 |
| action_score_p10_0_100 | 6 | 44.19 | 42.02 | 38.4 | 55.39 | 38.4 | 58.63 |
| mean_vx_body_mps | 6 | 4.033 | 4.159 | 3.039 | 4.724 | 2.72 | 4.867 |
| max_sustained_forward_2s_mps | 6 | 5.18 | 5.219 | 3.666 | 6.432 | 3.176 | 6.702 |
| cot_abs | 5 | 0.8866 | 0.8686 | 0.7426 | 1.033 | 0.7188 | 1.052 |
| cot_positive | 5 | 0.6103 | 0.5885 | 0.5241 | 0.7044 | 0.5097 | 0.7168 |
| cot_signed | 5 | 0.334 | 0.3253 | 0.3022 | 0.3758 | 0.3007 | 0.3811 |
| finish_cot_abs | 1 | 0.7177 | 0.7177 | 0.7177 | 0.7177 | 0.7177 | 0.7177 |
| finish_cot_signed | 1 | 0.3002 | 0.3002 | 0.3002 | 0.3002 | 0.3002 | 0.3002 |
| time_to_80pct_command_s | 2 | 4.09 | 4.09 | 1.181 | 7 | 0.8575 | 7.323 |
| max_command_overspeed_mps | 6 | 0.05609 | 0 | 0 | 0.2524 | 0 | 0.3366 |
