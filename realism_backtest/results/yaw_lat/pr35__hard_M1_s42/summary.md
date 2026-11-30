# Backtest: 20261130T185837Z

- Mode: **nominal**
- Started: 2026-11-30T18:58:37+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 8/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 74.544/100.
- Grades: GOOD 2430, WATCH 3528, POOR 929.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 61.042 | 0.500 |
| Body stability | 92.620 | 0.250 |
| Action smoothness | 60.156 | 0.100 |
| Actuator headroom | 99.013 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 61.5% | 1.535 m/s | 0.677 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 2 |
| tracking_tolerance_exceeded | 3 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | True | 84.433 | 72.780 | 0.192 | 0.731 | 0.074 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | True | 85.960 | 75.190 | 0.189 | 0.714 | 0.059 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | False | 75.750 | 60.926 | n/a | n/a | 0.051 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | True | 76.076 | 61.987 | n/a | n/a | 0.041 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | False | 69.042 | 55.149 | 0.225 | 0.444 | 0.359 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | True | 73.799 | 64.314 | 0.221 | 0.576 | 0.529 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | True | 66.274 | 55.088 | 0.244 | 0.827 | 1.605 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 62.441 | 55.313 | 0.265 | 0.806 | 1.292 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | False | 60.320 | 48.958 | 0.244 | 0.577 | 0.690 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | True | 82.713 | 71.500 | 0.179 | 0.694 | 0.096 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | True | 75.573 | 61.333 | n/a | n/a | 0.043 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | True | 86.595 | 75.814 | 0.181 | 0.721 | 0.048 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 75.851 | 61.051 | n/a | n/a | 0.057 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.301 | 0.037 | 0.004719 | 4.69 | -0.0005146 | 5.098 |
| vx_err_rms | 13 | 0.3803 | 0.07416 | 0.04209 | 1.417 | 0.0412 | 1.605 |
| pitch_abs_max | 13 | 0.08728 | 0.07778 | 0.03431 | 0.1442 | 0.02688 | 0.1785 |
| saturated_frac_worst_joint | 13 | 0.0375 | 0 | 0 | 0.2027 | 0 | 0.2196 |
| energy_J | 13 | 2603 | 514.5 | 261.6 | 9606 | 247.5 | 1.171e+04 |
| action_score_mean_0_100 | 13 | 74.99 | 75.75 | 61.59 | 86.21 | 60.32 | 86.6 |
| action_score_p10_0_100 | 13 | 63.03 | 61.33 | 52.64 | 75.44 | 48.96 | 75.81 |
| mean_vx_body_mps | 13 | 1.303 | 0.03701 | 0.004719 | 4.697 | -0.0005186 | 5.104 |
| max_sustained_forward_2s_mps | 13 | 1.535 | 0.09037 | 0.03246 | 5.494 | 0.03025 | 6.014 |
| cot_abs | 9 | 0.6767 | 0.7143 | 0.4966 | 0.8189 | 0.4439 | 0.8274 |
| cot_positive | 9 | 0.4461 | 0.451 | 0.3601 | 0.5355 | 0.3344 | 0.5356 |
| cot_signed | 9 | 0.2156 | 0.2213 | 0.1799 | 0.2564 | 0.1791 | 0.2645 |
| time_to_80pct_command_s | 9 | 1.137 | 1.066 | 0.4082 | 2.321 | 0.338 | 2.676 |
| max_command_overspeed_mps | 13 | 0.3243 | 0.2091 | 0 | 0.9904 | 0 | 1.669 |
