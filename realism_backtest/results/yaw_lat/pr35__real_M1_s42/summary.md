# Backtest: 20261130T185817Z

- Mode: **nominal**
- Started: 2026-11-30T18:58:17+00:00
- Cases: 13/13 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 13 completed (0.0%; 95% CI 0.0%–22.8%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 7/13 attempted (execution errors count as failures)
- Instrumented safety passes: 13/13
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 6887; unobserved final actions: 13; invalid-state rows: 0.
- Mean action outcome score: 75.459/100.
- Grades: GOOD 2712, WATCH 3314, POOR 861.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 62.339 | 0.500 |
| Body stability | 93.151 | 0.250 |
| Action smoothness | 61.520 | 0.100 |
| Actuator headroom | 98.999 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 13 | 53.8% | 1.511 m/s | 0.618 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| excessive_standing_drift | 3 |
| tracking_tolerance_exceeded | 3 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_yl_strafe_stand_p0-5_t001` | completed | 1659371871 | True | True | 85.583 | 74.535 | 0.192 | 0.680 | 0.069 |
| `0002_yl_strafe_stand_n0-5_t001` | completed | 1638295065 | True | True | 87.064 | 75.752 | 0.176 | 0.631 | 0.049 |
| `0003_yl_spin_stand_p1-0_t001` | completed | 2696850162 | True | False | 75.997 | 61.303 | n/a | n/a | 0.052 |
| `0004_yl_spin_stand_n1-0_t001` | completed | 478918230 | True | True | 76.327 | 62.238 | n/a | n/a | 0.038 |
| `0005_yl_yaw_step_walk_1-5_t001` | completed | 2340870604 | True | True | 74.016 | 57.520 | 0.248 | 0.379 | 0.253 |
| `0006_yl_strafe_moving_3mps_t001` | completed | 3387305061 | True | True | 73.801 | 65.248 | 0.231 | 0.544 | 0.509 |
| `0007_yl_strafe_moving_6mps_t001` | completed | 4095319652 | True | False | 61.824 | 50.482 | 0.246 | 0.775 | 1.544 |
| `0008_yl_turn_steady_5mps_t001` | completed | 936926403 | True | False | 64.746 | 55.696 | 0.257 | 0.761 | 1.270 |
| `0009_yl_diag_strafe_yaw_2mps_t001` | completed | 4168860216 | True | False | 62.754 | 52.016 | 0.254 | 0.529 | 0.518 |
| `0010_yl_strafe_stand_p0-5_lowgrip_t001` | completed | 2439632181 | True | True | 86.097 | 76.740 | 0.180 | 0.607 | 0.065 |
| `0011_yl_spin_stand_p1-0_lowgrip_t001` | completed | 1451695404 | True | False | 75.763 | 61.590 | n/a | n/a | 0.044 |
| `0012_yl_strafe_stand_p0-5_5kg_t001` | completed | 2473267741 | True | True | 86.955 | 76.194 | 0.182 | 0.658 | 0.047 |
| `0013_yl_spin_stand_p1-0_5kg_t001` | completed | 4082625169 | True | False | 75.946 | 61.605 | n/a | n/a | 0.057 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 13 | 1.283 | 0.03497 | 0.004182 | 4.78 | -0.00871 | 5.329 |
| vx_err_rms | 13 | 0.3471 | 0.06484 | 0.04147 | 1.379 | 0.03778 | 1.544 |
| pitch_abs_max | 13 | 0.08104 | 0.08324 | 0.03138 | 0.142 | 0.02592 | 0.154 |
| saturated_frac_worst_joint | 13 | 0.04018 | 0 | 0 | 0.2181 | 0 | 0.2354 |
| energy_J | 13 | 2397 | 431.9 | 243.2 | 9210 | 230.3 | 1.144e+04 |
| action_score_mean_0_100 | 13 | 75.91 | 75.95 | 62.38 | 87 | 61.82 | 87.06 |
| action_score_p10_0_100 | 13 | 63.92 | 61.61 | 51.4 | 76.41 | 50.48 | 76.74 |
| mean_vx_body_mps | 13 | 1.284 | 0.03498 | 0.004186 | 4.785 | -0.008703 | 5.335 |
| max_sustained_forward_2s_mps | 13 | 1.511 | 0.0809 | 0.03376 | 5.617 | 0.03277 | 6.28 |
| cot_abs | 9 | 0.6182 | 0.6313 | 0.4392 | 0.7689 | 0.3795 | 0.7745 |
| cot_positive | 9 | 0.4183 | 0.4037 | 0.3433 | 0.5096 | 0.3138 | 0.5103 |
| cot_signed | 9 | 0.2184 | 0.2306 | 0.1775 | 0.2555 | 0.176 | 0.2568 |
| time_to_80pct_command_s | 9 | 1.134 | 1.24 | 0.3985 | 1.981 | 0.3305 | 2.259 |
| max_command_overspeed_mps | 13 | 0.2571 | 0.192 | 0 | 0.7794 | 0 | 1.177 |
