# Backtest: 20261128T212237Z

- Mode: **nominal**
- Started: 2026-11-28T21:22:37+00:00
- Cases: 6/6 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 1 / 6 completed (16.7%; 95% CI 3.0%–56.4%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/6 attempted (execution errors count as failures)
- Instrumented safety passes: 5/6
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 2523; unobserved final actions: 6; invalid-state rows: 0.
- Mean action outcome score: 56.296/100.
- Grades: GOOD 45, WATCH 1029, POOR 1449.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 38.381 | 0.500 |
| Body stability | 83.206 | 0.250 |
| Action smoothness | 20.540 | 0.100 |
| Actuator headroom | 95.000 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 6 | 0.0% | 5.238 m/s | 0.957 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 4 |
| insufficient_progress | 5 |
| safety:tilt_over_70_deg | 1 |
| terrain_coverage_exit | 4 |
| tracking_tolerance_exceeded | 6 |

| Safety failure reason | Cases |
|---|---:|
| tilt_over_70_deg | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 54.246 | 39.348 | 0.382 | 0.990 | 4.440 |
| `0002_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | False | False | 53.215 | 36.538 | n/a | n/a | 6.057 |
| `0003_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 56.584 | 40.431 | 0.351 | 0.949 | 4.177 |
| `0004_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 51.196 | 37.738 | 0.336 | 1.025 | 3.136 |
| `0005_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | False | 73.231 | 64.242 | 0.303 | 0.707 | 0.793 |
| `0006_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 54.795 | 38.404 | 0.422 | 1.114 | 4.658 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 6 | 4.079 | 4.19 | 2.626 | 5.772 | 2.609 | 6.141 |
| vx_err_rms | 6 | 3.877 | 4.309 | 1.378 | 5.708 | 0.7928 | 6.057 |
| pitch_abs_max | 6 | 0.3309 | 0.3176 | 0.221 | 0.4695 | 0.2191 | 0.4869 |
| saturated_frac_worst_joint | 6 | 0.3992 | 0.4695 | 0.1177 | 0.5617 | 0.06082 | 0.57 |
| energy_J | 6 | 8432 | 1.007e+04 | 2475 | 1.298e+04 | 2373 | 1.332e+04 |
| action_score_mean_0_100 | 6 | 57.21 | 54.52 | 51.7 | 69.07 | 51.2 | 73.23 |
| action_score_p10_0_100 | 6 | 42.78 | 38.88 | 36.84 | 58.29 | 36.54 | 64.24 |
| mean_vx_body_mps | 6 | 4.084 | 4.195 | 2.632 | 5.779 | 2.614 | 6.148 |
| max_sustained_forward_2s_mps | 6 | 5.238 | 5.089 | 3.162 | 7.829 | 3.097 | 8.262 |
| cot_abs | 5 | 0.9567 | 0.9901 | 0.7549 | 1.096 | 0.7065 | 1.114 |
| cot_positive | 5 | 0.6577 | 0.6803 | 0.5336 | 0.7513 | 0.5046 | 0.7677 |
| cot_signed | 5 | 0.3587 | 0.3509 | 0.3094 | 0.4137 | 0.3027 | 0.4217 |
| finish_cot_abs | 1 | 0.7065 | 0.7065 | 0.7065 | 0.7065 | 0.7065 | 0.7065 |
| finish_cot_signed | 1 | 0.3027 | 0.3027 | 0.3027 | 0.3027 | 0.3027 | 0.3027 |
| time_to_80pct_command_s | 3 | 4.289 | 3.085 | 1.136 | 8.286 | 0.919 | 8.863 |
| max_command_overspeed_mps | 6 | 0.07917 | 0 | 0 | 0.2514 | 0 | 0.2653 |
