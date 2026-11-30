# Backtest: 20261130T185149Z

- Mode: **nominal**
- Started: 2026-11-30T18:51:49+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 11/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 75.675/100.
- Grades: GOOD 2709, WATCH 2705, POOR 1473.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 62.526 | 0.500 |
| Body stability | 91.929 | 0.250 |
| Action smoothness | 65.538 | 0.100 |
| Actuator headroom | 99.172 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 84.6% | 1.426 m/s | 0.608 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 1 |
| tracking_tolerance_exceeded | 1 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | True | 84.419 | 75.976 | 0.196 | 0.683 | 0.091 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | True | 84.363 | 74.541 | 0.222 | 0.706 | 0.100 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | True | 73.959 | 56.554 | n/a | n/a | 0.052 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | True | 73.698 | 54.907 | n/a | n/a | 0.116 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 78.722 | 64.692 | 0.345 | 0.374 | 0.242 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | True | 79.469 | 67.056 | 0.420 | 0.452 | 0.592 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | True | 64.721 | 51.416 | 0.363 | 0.723 | 1.869 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 60.265 | 43.461 | 0.414 | 0.744 | 1.514 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | True | 70.664 | 56.500 | 0.377 | 0.426 | 0.317 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | True | 86.665 | 78.035 | 0.165 | 0.632 | 0.064 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | False | 71.661 | 53.552 | n/a | n/a | 0.154 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | True | 83.276 | 72.966 | 0.180 | 0.737 | 0.089 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | True | 73.717 | 54.656 | n/a | n/a | 0.111 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.188 | 0.07145 | -0.03446 | 4.473 | -0.1018 | 4.91 |
| vx_err_rms | 13 | 0.4085 | 0.1165 | 0.05912 | 1.656 | 0.05151 | 1.869 |
| pitch_abs_max | 13 | 0.1347 | 0.1205 | 0.07611 | 0.246 | 0.0519 | 0.2701 |
| saturated_frac_worst_joint | 13 | 0.08129 | 0 | 0 | 0.5041 | 0 | 0.5417 |
| energy_J | 13 | 2202 | 783.8 | 404.7 | 8135 | 400.5 | 9732 |
| action_score_mean_0_100 | 13 | 75.82 | 73.96 | 62.94 | 85.32 | 60.27 | 86.67 |
| action_score_p10_0_100 | 13 | 61.87 | 56.55 | 48.23 | 76.8 | 43.46 | 78.04 |
| mean_vx_body_mps | 13 | 1.19 | 0.07147 | -0.03446 | 4.479 | -0.1018 | 4.915 |
| max_sustained_forward_2s_mps | 13 | 1.426 | 0.1392 | 0.03023 | 5.498 | 0.01244 | 5.871 |
| cot_abs | 9 | 0.6085 | 0.6833 | 0.3944 | 0.7413 | 0.3737 | 0.7442 |
| cot_positive | 9 | 0.4532 | 0.4395 | 0.3749 | 0.5646 | 0.3592 | 0.5791 |
| cot_signed | 9 | 0.2978 | 0.3448 | 0.1709 | 0.4174 | 0.1652 | 0.4196 |
| time_to_80pct_command_s | 9 | 1.149 | 0.775 | 0.3753 | 2.743 | 0.3465 | 2.879 |
| max_command_overspeed_mps | 13 | 0.1331 | 0.04896 | 0 | 0.5535 | 0 | 0.8206 |
