# Backtest: 20261130T185716Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:16+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 9/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 74.131/100.
- Grades: GOOD 2518, WATCH 3177, POOR 1192.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 59.388 | 0.500 |
| Body stability | 91.697 | 0.250 |
| Action smoothness | 67.146 | 0.100 |
| Actuator headroom | 98.655 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 69.2% | 1.414 m/s | 0.656 |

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
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | True | 85.433 | 76.291 | 0.190 | 0.675 | 0.067 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | True | 84.655 | 72.320 | 0.227 | 0.818 | 0.080 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | True | 76.759 | 63.269 | n/a | n/a | 0.065 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | False | 77.029 | 63.206 | n/a | n/a | 0.072 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 78.852 | 61.610 | 0.314 | 0.354 | 0.167 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | True | 64.764 | 53.967 | 0.485 | 0.645 | 0.554 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | False | 54.379 | 42.050 | 0.457 | 0.847 | 2.053 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 55.386 | 39.742 | 0.449 | 0.830 | 1.299 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | True | 67.670 | 52.807 | 0.270 | 0.471 | 0.386 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | True | 85.770 | 76.404 | 0.161 | 0.580 | 0.069 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | True | 76.584 | 62.390 | n/a | n/a | 0.055 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | True | 85.018 | 74.971 | 0.171 | 0.683 | 0.066 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 77.589 | 63.151 | n/a | n/a | 0.050 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.202 | 0.04878 | 0.02742 | 4.214 | 0.02577 | 4.264 |
| vx_err_rms | 13 | 0.3834 | 0.07213 | 0.05307 | 1.6 | 0.05046 | 2.053 |
| pitch_abs_max | 13 | 0.1147 | 0.08985 | 0.04142 | 0.2688 | 0.03348 | 0.2874 |
| saturated_frac_worst_joint | 13 | 0.2256 | 0 | 0 | 0.9823 | 0 | 0.985 |
| energy_J | 13 | 2313 | 434.6 | 167.4 | 8748 | 160.3 | 9727 |
| action_score_mean_0_100 | 13 | 74.61 | 77.03 | 54.98 | 85.57 | 54.38 | 85.77 |
| action_score_p10_0_100 | 13 | 61.71 | 63.15 | 41.13 | 76.34 | 39.74 | 76.4 |
| mean_vx_body_mps | 13 | 1.204 | 0.04878 | 0.02742 | 4.219 | 0.02578 | 4.27 |
| max_sustained_forward_2s_mps | 13 | 1.414 | 0.09746 | 0.05615 | 5.143 | 0.05492 | 5.221 |
| cot_abs | 9 | 0.656 | 0.6752 | 0.4008 | 0.8404 | 0.3541 | 0.847 |
| cot_positive | 9 | 0.4792 | 0.4328 | 0.3484 | 0.6469 | 0.3339 | 0.6519 |
| cot_signed | 9 | 0.3025 | 0.2698 | 0.1649 | 0.4737 | 0.1608 | 0.485 |
| time_to_80pct_command_s | 9 | 0.7426 | 0.2375 | 0.2158 | 2.398 | 0.209 | 2.566 |
| max_command_overspeed_mps | 13 | 0.2349 | 0.1041 | 0 | 0.7905 | 0 | 1.018 |
