# Backtest: 20261130T185816Z

- Mode: **nominal**
- Started: 2026-11-30T18:58:16+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 5/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 74.895/100.
- Grades: GOOD 2758, WATCH 2375, POOR 1754.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 61.769 | 0.500 |
| Body stability | 91.360 | 0.250 |
| Action smoothness | 62.983 | 0.100 |
| Actuator headroom | 99.152 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 38.5% | 1.441 m/s | 0.630 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 3 |
| tracking_tolerance_exceeded | 5 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | True | 86.202 | 76.176 | 0.164 | 0.738 | 0.057 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | True | 84.176 | 73.786 | 0.197 | 0.711 | 0.100 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | False | 72.311 | 53.809 | n/a | n/a | 0.080 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | True | 72.223 | 53.073 | n/a | n/a | 0.146 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 78.249 | 64.363 | 0.346 | 0.377 | 0.246 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | False | 79.746 | 67.746 | 0.399 | 0.451 | 0.582 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | False | 60.025 | 48.927 | 0.363 | 0.739 | 1.834 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 58.264 | 41.304 | 0.418 | 0.771 | 1.496 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | True | 70.368 | 55.819 | 0.371 | 0.431 | 0.312 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | False | 85.584 | 76.378 | 0.158 | 0.691 | 0.074 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | False | 71.145 | 52.128 | n/a | n/a | 0.178 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | False | 84.567 | 73.102 | 0.144 | 0.759 | 0.044 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 73.026 | 53.594 | n/a | n/a | 0.092 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.192 | 0.06499 | -0.05158 | 4.55 | -0.1118 | 5.015 |
| vx_err_rms | 13 | 0.4033 | 0.1459 | 0.05192 | 1.631 | 0.04397 | 1.834 |
| pitch_abs_max | 13 | 0.1405 | 0.1165 | 0.06811 | 0.2279 | 0.0598 | 0.2496 |
| saturated_frac_worst_joint | 13 | 0.08353 | 0 | 0 | 0.5318 | 0 | 0.5442 |
| energy_J | 13 | 2343 | 1057 | 434.9 | 8554 | 412.2 | 1.02e+04 |
| action_score_mean_0_100 | 13 | 75.07 | 73.03 | 59.32 | 85.83 | 58.26 | 86.2 |
| action_score_p10_0_100 | 13 | 60.78 | 55.82 | 45.88 | 76.26 | 41.3 | 76.38 |
| mean_vx_body_mps | 13 | 1.194 | 0.06501 | -0.05164 | 4.556 | -0.1118 | 5.021 |
| max_sustained_forward_2s_mps | 13 | 1.441 | 0.1473 | 0.012 | 5.647 | 0.006751 | 6.063 |
| cot_abs | 9 | 0.6299 | 0.7109 | 0.3986 | 0.7663 | 0.3768 | 0.7711 |
| cot_positive | 9 | 0.4571 | 0.4508 | 0.3774 | 0.5771 | 0.3616 | 0.5944 |
| cot_signed | 9 | 0.2844 | 0.3463 | 0.1492 | 0.4103 | 0.1435 | 0.4177 |
| time_to_80pct_command_s | 9 | 1.043 | 0.569 | 0.3189 | 2.661 | 0.3105 | 2.875 |
| max_command_overspeed_mps | 13 | 0.202 | 0.09499 | 0 | 0.8122 | 0 | 0.9959 |
