# Backtest: 20261130T185756Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:56+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 8/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 74.759/100.
- Grades: GOOD 2530, WATCH 3291, POOR 1066.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 60.179 | 0.500 |
| Body stability | 92.454 | 0.250 |
| Action smoothness | 67.538 | 0.100 |
| Actuator headroom | 98.683 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 61.5% | 1.439 m/s | 0.646 |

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
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | True | 85.433 | 76.291 | 0.190 | 0.675 | 0.067 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | True | 84.655 | 72.320 | 0.227 | 0.818 | 0.080 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | True | 76.759 | 63.269 | n/a | n/a | 0.065 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | False | 77.029 | 63.206 | n/a | n/a | 0.072 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 78.852 | 61.610 | 0.314 | 0.354 | 0.167 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | False | 61.522 | 53.102 | 0.494 | 0.621 | 0.515 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | False | 60.264 | 49.153 | 0.384 | 0.813 | 1.652 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 60.883 | 44.440 | 0.445 | 0.801 | 1.410 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | True | 67.670 | 52.807 | 0.270 | 0.471 | 0.386 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | True | 85.770 | 76.404 | 0.161 | 0.580 | 0.069 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | True | 76.584 | 62.390 | n/a | n/a | 0.055 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | True | 85.018 | 74.971 | 0.171 | 0.683 | 0.066 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 77.589 | 63.151 | n/a | n/a | 0.050 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.235 | 0.04878 | 0.02742 | 4.382 | 0.02577 | 4.87 |
| vx_err_rms | 13 | 0.3581 | 0.07213 | 0.05307 | 1.507 | 0.05046 | 1.652 |
| pitch_abs_max | 13 | 0.1006 | 0.08985 | 0.04142 | 0.2119 | 0.03348 | 0.264 |
| saturated_frac_worst_joint | 13 | 0.2264 | 0 | 0 | 0.9809 | 0 | 0.9829 |
| energy_J | 13 | 2317 | 434.6 | 167.4 | 8760 | 160.3 | 1.082e+04 |
| action_score_mean_0_100 | 13 | 75.23 | 77.03 | 60.64 | 85.57 | 60.26 | 85.77 |
| action_score_p10_0_100 | 13 | 62.55 | 63.15 | 47.27 | 76.34 | 44.44 | 76.4 |
| mean_vx_body_mps | 13 | 1.236 | 0.04878 | 0.02742 | 4.387 | 0.02578 | 4.875 |
| max_sustained_forward_2s_mps | 13 | 1.439 | 0.09746 | 0.05615 | 5.211 | 0.05492 | 5.747 |
| cot_abs | 9 | 0.6463 | 0.6752 | 0.4008 | 0.8162 | 0.3541 | 0.8182 |
| cot_positive | 9 | 0.4707 | 0.4328 | 0.3484 | 0.6132 | 0.3339 | 0.6229 |
| cot_signed | 9 | 0.2951 | 0.2698 | 0.1649 | 0.4745 | 0.1608 | 0.4943 |
| time_to_80pct_command_s | 9 | 0.7447 | 0.2375 | 0.2158 | 2.375 | 0.209 | 2.398 |
| max_command_overspeed_mps | 13 | 0.2509 | 0.1587 | 0 | 0.6997 | 0 | 0.8255 |
