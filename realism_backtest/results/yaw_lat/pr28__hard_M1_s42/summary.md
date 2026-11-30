# Backtest: 20261130T185716Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:16+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 69.923/100.
- Grades: GOOD 1677, WATCH 3595, POOR 1615.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 51.203 | 0.500 |
| Body stability | 90.461 | 0.250 |
| Action smoothness | 68.329 | 0.100 |
| Actuator headroom | 99.156 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 15.4% | 1.488 m/s | 0.852 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 3 |
| insufficient_progress | 4 |
| tracking_tolerance_exceeded | 8 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | False | 78.805 | 67.383 | n/a | n/a | 0.029 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | False | 78.872 | 67.260 | n/a | n/a | 0.029 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | False | 76.177 | 61.553 | n/a | n/a | 0.050 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | False | 76.150 | 62.099 | n/a | n/a | 0.059 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 63.662 | 50.102 | 0.493 | 1.098 | 0.552 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | False | 63.300 | 51.557 | 0.476 | 0.680 | 0.645 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | False | 54.930 | 42.848 | 0.403 | 0.783 | 1.666 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 56.940 | 40.658 | 0.445 | 0.819 | 1.226 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | False | 58.079 | 45.353 | 0.526 | 0.880 | 0.567 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | False | 78.723 | 67.209 | n/a | n/a | 0.029 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | True | 75.960 | 62.059 | n/a | n/a | 0.046 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | False | 78.936 | 67.423 | n/a | n/a | 0.024 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 76.429 | 61.522 | n/a | n/a | 0.048 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.289 | 0.0112 | -0.01416 | 4.502 | -0.01771 | 4.809 |
| vx_err_rms | 13 | 0.3824 | 0.05002 | 0.02708 | 1.402 | 0.02413 | 1.666 |
| pitch_abs_max | 13 | 0.1162 | 0.04753 | 0.01323 | 0.2721 | 0.01303 | 0.2741 |
| saturated_frac_worst_joint | 13 | 0.1337 | 0 | 0 | 0.4675 | 0 | 0.5079 |
| energy_J | 13 | 2866 | 243 | 40.14 | 8965 | 39.12 | 1.034e+04 |
| action_score_mean_0_100 | 13 | 70.54 | 76.15 | 56.14 | 78.9 | 54.93 | 78.94 |
| action_score_p10_0_100 | 13 | 57.46 | 61.55 | 41.97 | 67.4 | 40.66 | 67.42 |
| mean_vx_body_mps | 13 | 1.29 | 0.01122 | -0.0142 | 4.508 | -0.01775 | 4.814 |
| max_sustained_forward_2s_mps | 13 | 1.488 | 0.0331 | 0.01701 | 5.359 | 0.01623 | 5.71 |
| cot_abs | 5 | 0.8519 | 0.8193 | 0.7007 | 1.054 | 0.6801 | 1.098 |
| cot_positive | 5 | 0.6602 | 0.6321 | 0.5811 | 0.7768 | 0.5782 | 0.7953 |
| cot_signed | 5 | 0.4685 | 0.4763 | 0.4111 | 0.519 | 0.4027 | 0.5255 |
| time_to_80pct_command_s | 5 | 1.136 | 0.594 | 0.2452 | 2.615 | 0.2325 | 2.839 |
| max_command_overspeed_mps | 13 | 0.2542 | 0 | 0 | 1.012 | 0 | 1.148 |
