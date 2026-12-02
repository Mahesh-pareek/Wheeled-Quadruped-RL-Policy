# Backtest: 20261130T185656Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:56+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 7/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 74.746/100.
- Grades: GOOD 2575, WATCH 3244, POOR 1068.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 60.271 | 0.500 |
| Body stability | 92.043 | 0.250 |
| Action smoothness | 67.999 | 0.100 |
| Actuator headroom | 98.669 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 53.8% | 1.412 m/s | 0.630 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 4 |
| tracking_tolerance_exceeded | 2 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | True | 85.122 | 75.443 | 0.200 | 0.633 | 0.080 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | True | 83.692 | 71.199 | 0.237 | 0.763 | 0.078 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | False | 77.166 | 63.383 | n/a | n/a | 0.065 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | False | 77.499 | 63.439 | n/a | n/a | 0.062 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 79.654 | 62.558 | 0.317 | 0.352 | 0.160 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | True | 65.367 | 55.796 | 0.488 | 0.629 | 0.524 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | False | 55.677 | 44.263 | 0.430 | 0.802 | 1.831 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 57.715 | 43.177 | 0.438 | 0.816 | 1.186 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | True | 70.534 | 53.225 | 0.292 | 0.457 | 0.330 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | True | 86.531 | 78.729 | 0.153 | 0.523 | 0.067 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | False | 76.679 | 62.957 | n/a | n/a | 0.059 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | True | 84.042 | 73.381 | 0.178 | 0.691 | 0.076 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 77.588 | 62.990 | n/a | n/a | 0.057 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.222 | 0.04971 | 0.03554 | 4.413 | 0.03382 | 4.491 |
| vx_err_rms | 13 | 0.352 | 0.07826 | 0.05855 | 1.444 | 0.05727 | 1.831 |
| pitch_abs_max | 13 | 0.1019 | 0.08217 | 0.03861 | 0.2166 | 0.03375 | 0.2496 |
| saturated_frac_worst_joint | 13 | 0.2288 | 0 | 0 | 0.9921 | 0 | 0.996 |
| energy_J | 13 | 2266 | 362.6 | 145.5 | 8809 | 139.9 | 9865 |
| action_score_mean_0_100 | 13 | 75.17 | 77.5 | 56.9 | 85.69 | 55.68 | 86.53 |
| action_score_p10_0_100 | 13 | 62.35 | 62.99 | 43.83 | 76.76 | 43.18 | 78.73 |
| mean_vx_body_mps | 13 | 1.223 | 0.04972 | 0.03554 | 4.418 | 0.03383 | 4.495 |
| max_sustained_forward_2s_mps | 13 | 1.412 | 0.09971 | 0.06839 | 5.167 | 0.06694 | 5.608 |
| cot_abs | 9 | 0.6297 | 0.6328 | 0.394 | 0.8108 | 0.3518 | 0.8163 |
| cot_positive | 9 | 0.4666 | 0.4346 | 0.3359 | 0.6226 | 0.3344 | 0.627 |
| cot_signed | 9 | 0.3035 | 0.2917 | 0.163 | 0.4676 | 0.1531 | 0.4877 |
| time_to_80pct_command_s | 9 | 0.637 | 0.2525 | 0.2184 | 1.952 | 0.214 | 2.314 |
| max_command_overspeed_mps | 13 | 0.1829 | 0.07274 | 0 | 0.6482 | 0 | 0.6618 |
