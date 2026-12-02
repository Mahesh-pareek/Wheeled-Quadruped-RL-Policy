# Backtest: 20261130T185617Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:18+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 6/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 73.881/100.
- Grades: GOOD 3078, WATCH 2247, POOR 1562.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 61.517 | 0.500 |
| Body stability | 92.048 | 0.250 |
| Action smoothness | 53.504 | 0.100 |
| Actuator headroom | 98.401 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 46.2% | 1.606 m/s | 0.893 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 3 |
| tracking_tolerance_exceeded | 4 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | True | 87.705 | 81.659 | 0.416 | 1.211 | 0.056 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | True | 88.456 | 82.538 | 0.387 | 1.167 | 0.050 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | True | 73.612 | 59.123 | n/a | n/a | 0.041 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | False | 73.561 | 59.084 | n/a | n/a | 0.037 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 72.324 | 57.762 | 0.329 | 0.451 | 0.279 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | False | 69.352 | 57.872 | 0.450 | 0.647 | 0.594 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | False | 61.545 | 50.750 | 0.384 | 0.918 | 1.359 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 54.594 | 40.814 | 0.426 | 0.916 | 1.282 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | False | 63.297 | 51.502 | 0.388 | 0.532 | 0.363 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | True | 87.576 | 82.609 | 0.401 | 1.179 | 0.048 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | False | 73.017 | 58.992 | n/a | n/a | 0.039 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | True | 88.404 | 84.407 | 0.338 | 1.012 | 0.041 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 72.823 | 58.608 | n/a | n/a | 0.099 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.411 | 0.04004 | 0.01663 | 5.425 | 0.008778 | 5.707 |
| vx_err_rms | 13 | 0.3298 | 0.05644 | 0.03815 | 1.313 | 0.03689 | 1.359 |
| pitch_abs_max | 13 | 0.08916 | 0.07521 | 0.03213 | 0.1451 | 0.02775 | 0.1487 |
| saturated_frac_worst_joint | 13 | 0.1815 | 0 | 0 | 0.9995 | 0 | 0.9996 |
| energy_J | 13 | 3203 | 820.8 | 438.8 | 1.248e+04 | 429.5 | 1.459e+04 |
| action_score_mean_0_100 | 13 | 74.33 | 73.02 | 58.76 | 88.42 | 54.59 | 88.46 |
| action_score_p10_0_100 | 13 | 63.52 | 58.99 | 46.78 | 83.33 | 40.81 | 84.41 |
| mean_vx_body_mps | 13 | 1.412 | 0.04009 | 0.01664 | 5.431 | 0.008862 | 5.713 |
| max_sustained_forward_2s_mps | 13 | 1.606 | 0.0706 | 0.04762 | 6.223 | 0.04516 | 6.389 |
| cot_abs | 9 | 0.8926 | 0.9181 | 0.4834 | 1.198 | 0.451 | 1.211 |
| cot_positive | 9 | 0.6417 | 0.6713 | 0.4179 | 0.8041 | 0.3899 | 0.8135 |
| cot_signed | 9 | 0.3909 | 0.3875 | 0.3324 | 0.4407 | 0.3288 | 0.4502 |
| time_to_80pct_command_s | 9 | 0.5749 | 0.3615 | 0.2041 | 1.52 | 0.2005 | 1.698 |
| max_command_overspeed_mps | 13 | 0.3221 | 0.1344 | 0 | 0.9437 | 0 | 1.396 |
