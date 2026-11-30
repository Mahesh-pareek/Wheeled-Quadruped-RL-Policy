# Backtest: 20261130T185656Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:56+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 70.383/100.
- Grades: GOOD 1724, WATCH 3627, POOR 1536.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 51.595 | 0.500 |
| Body stability | 90.905 | 0.250 |
| Action smoothness | 69.814 | 0.100 |
| Actuator headroom | 99.190 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 7.7% | 1.494 m/s | 0.801 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 4 |
| insufficient_progress | 4 |
| tracking_tolerance_exceeded | 8 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | False | 78.823 | 67.340 | n/a | n/a | 0.027 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | False | 79.019 | 67.335 | n/a | n/a | 0.027 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | False | 76.489 | 61.738 | n/a | n/a | 0.041 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | False | 76.708 | 62.571 | n/a | n/a | 0.040 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 62.683 | 50.217 | 0.475 | 1.038 | 0.539 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | False | 65.310 | 52.629 | 0.471 | 0.666 | 0.650 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | False | 56.023 | 45.445 | 0.382 | 0.731 | 1.557 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 58.459 | 41.529 | 0.429 | 0.765 | 1.166 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | False | 58.657 | 46.474 | 0.512 | 0.806 | 0.562 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | False | 78.801 | 67.227 | n/a | n/a | 0.027 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | False | 76.501 | 62.144 | n/a | n/a | 0.035 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | False | 78.982 | 67.389 | n/a | n/a | 0.021 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 76.316 | 61.863 | n/a | n/a | 0.039 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.319 | 0.01396 | -0.002729 | 4.648 | -0.01035 | 5.015 |
| vx_err_rms | 13 | 0.3639 | 0.03963 | 0.02451 | 1.322 | 0.02148 | 1.557 |
| pitch_abs_max | 13 | 0.105 | 0.04878 | 0.01221 | 0.2419 | 0.01137 | 0.2471 |
| saturated_frac_worst_joint | 13 | 0.1384 | 0 | 0 | 0.4742 | 0 | 0.5112 |
| energy_J | 13 | 2743 | 222.5 | 38.08 | 8643 | 37.46 | 1.008e+04 |
| action_score_mean_0_100 | 13 | 70.98 | 76.49 | 57.48 | 79 | 56.02 | 79.02 |
| action_score_p10_0_100 | 13 | 57.99 | 61.86 | 43.88 | 67.36 | 41.53 | 67.39 |
| mean_vx_body_mps | 13 | 1.32 | 0.01397 | -0.002738 | 4.653 | -0.01037 | 5.02 |
| max_sustained_forward_2s_mps | 13 | 1.494 | 0.03793 | 0.02081 | 5.4 | 0.01644 | 5.903 |
| cot_abs | 5 | 0.801 | 0.7648 | 0.6788 | 0.9912 | 0.6658 | 1.038 |
| cot_positive | 5 | 0.6273 | 0.597 | 0.5585 | 0.7367 | 0.5561 | 0.7561 |
| cot_signed | 5 | 0.4535 | 0.4706 | 0.3911 | 0.5042 | 0.3816 | 0.5116 |
| time_to_80pct_command_s | 5 | 1.044 | 0.5845 | 0.2577 | 2.337 | 0.2425 | 2.537 |
| max_command_overspeed_mps | 13 | 0.2275 | 0 | 0 | 0.8789 | 0 | 0.9119 |
