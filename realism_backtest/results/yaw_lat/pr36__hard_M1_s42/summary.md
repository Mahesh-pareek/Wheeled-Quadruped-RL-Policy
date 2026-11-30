# Backtest: 20261130T185636Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:36+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 7/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 73.415/100.
- Grades: GOOD 3015, WATCH 2236, POOR 1636.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 61.005 | 0.500 |
| Body stability | 91.619 | 0.250 |
| Action smoothness | 52.535 | 0.100 |
| Actuator headroom | 98.363 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 53.8% | 1.612 m/s | 0.920 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 2 |
| tracking_tolerance_exceeded | 4 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | True | 87.204 | 81.239 | 0.395 | 1.211 | 0.066 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | True | 87.981 | 82.700 | 0.367 | 1.156 | 0.046 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | True | 73.412 | 59.408 | n/a | n/a | 0.040 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | True | 73.773 | 58.974 | n/a | n/a | 0.037 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 71.321 | 55.525 | 0.334 | 0.525 | 0.386 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | False | 68.815 | 58.486 | 0.466 | 0.689 | 0.529 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | False | 60.575 | 49.495 | 0.393 | 0.922 | 1.375 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 53.882 | 40.233 | 0.437 | 0.926 | 1.272 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | False | 61.949 | 50.517 | 0.393 | 0.597 | 0.367 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | True | 87.155 | 82.483 | 0.406 | 1.235 | 0.056 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | False | 72.885 | 59.071 | n/a | n/a | 0.043 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | True | 88.845 | 82.668 | 0.315 | 1.023 | 0.044 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 72.815 | 58.831 | n/a | n/a | 0.091 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.401 | 0.04956 | 0.01209 | 5.381 | 0.004585 | 5.705 |
| vx_err_rms | 13 | 0.3347 | 0.0662 | 0.0388 | 1.313 | 0.03686 | 1.375 |
| pitch_abs_max | 13 | 0.09613 | 0.09163 | 0.03424 | 0.1705 | 0.03311 | 0.179 |
| saturated_frac_worst_joint | 13 | 0.1893 | 0 | 0 | 0.9991 | 0 | 0.9992 |
| energy_J | 13 | 3289 | 848.9 | 446.7 | 1.247e+04 | 432.8 | 1.463e+04 |
| action_score_mean_0_100 | 13 | 73.89 | 72.89 | 57.9 | 88.33 | 53.88 | 88.85 |
| action_score_p10_0_100 | 13 | 63.05 | 58.97 | 45.79 | 82.68 | 40.23 | 82.7 |
| mean_vx_body_mps | 13 | 1.403 | 0.04954 | 0.01212 | 5.389 | 0.004655 | 5.712 |
| max_sustained_forward_2s_mps | 13 | 1.612 | 0.09506 | 0.04435 | 6.195 | 0.04048 | 6.379 |
| cot_abs | 9 | 0.9203 | 0.9263 | 0.5535 | 1.225 | 0.5248 | 1.235 |
| cot_positive | 9 | 0.655 | 0.6691 | 0.4555 | 0.8134 | 0.4292 | 0.8205 |
| cot_signed | 9 | 0.3896 | 0.3932 | 0.3228 | 0.4548 | 0.3155 | 0.4665 |
| time_to_80pct_command_s | 9 | 0.5913 | 0.383 | 0.207 | 1.532 | 0.203 | 1.683 |
| max_command_overspeed_mps | 13 | 0.3756 | 0.1369 | 0 | 1.094 | 0 | 1.4 |
