# Backtest: 20261110T211116Z

- Mode: **nominal**
- Started: 2026-11-10T21:11:16+00:00
- Cases: 14/14 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 14 completed (0.0%; 95% CI 0.0%–21.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 5/14 attempted (execution errors count as failures)
- Instrumented safety passes: 14/14
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13886; unobserved final actions: 14; invalid-state rows: 0.
- Mean action outcome score: 67.909/100.
- Grades: GOOD 3152, WATCH 6412, POOR 4322.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 58.727 | 0.500 |
| Body stability | 85.832 | 0.250 |
| Action smoothness | 31.344 | 0.100 |
| Actuator headroom | 93.023 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| stress | 14 | 35.7% | 4.141 m/s | 0.630 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|
| flat | fail | 0 / 2 | 0.0% | 0.0%–65.8% |
| ice | fail | 5 / 9 | 55.6% | 26.7%–81.1% |
| sand | fail | 0 / 3 | 0.0% | 0.0%–56.2% |

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 3 |
| tracking_tolerance_exceeded | 9 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_nominal_fast_t001` | completed | 2907031367 | True | False | 53.135 | 40.808 | 0.391 | 0.938 | 1.637 |
| `0002_ice_mu0-05_cruise_t001` | completed | 2817179561 | True | True | 90.383 | 76.687 | 0.169 | 0.280 | 0.223 |
| `0003_ice_mu0-05_maneuver_t001` | completed | 3670566382 | True | False | 79.361 | 59.871 | 0.304 | 0.559 | 0.514 |
| `0004_ice_mu0-05_fast_t001` | completed | 1134739730 | True | False | 59.790 | 54.016 | 0.573 | 1.175 | 5.533 |
| `0005_ice_mu0-10_cruise_t001` | completed | 3326860956 | True | True | 92.750 | 89.750 | 0.153 | 0.219 | 0.144 |
| `0006_ice_mu0-10_maneuver_t001` | completed | 163764982 | True | True | 84.855 | 65.942 | 0.214 | 0.352 | 0.376 |
| `0007_ice_mu0-10_fast_t001` | completed | 2625163320 | True | False | 62.668 | 55.483 | 0.406 | 0.836 | 4.501 |
| `0008_ice_mu0-18_cruise_t001` | completed | 3782381714 | True | True | 93.821 | 92.105 | 0.151 | 0.201 | 0.102 |
| `0009_ice_mu0-18_maneuver_t001` | completed | 3825695293 | True | True | 86.928 | 69.212 | 0.197 | 0.289 | 0.293 |
| `0010_ice_mu0-18_fast_t001` | completed | 3056360696 | True | False | 64.626 | 57.211 | 0.347 | 0.697 | 3.925 |
| `0011_sand_long_v5-5_t001` | completed | 1475562336 | True | False | 69.401 | 62.552 | 0.262 | 0.715 | 1.492 |
| `0012_sand_long_v8-0_t001` | completed | 2195559758 | True | False | 56.462 | 42.852 | 0.387 | 0.978 | 1.470 |
| `0013_sand_long_loaded_t001` | completed | 1431473010 | True | False | 71.765 | 66.219 | 0.221 | 0.596 | 1.358 |
| `0014_nominal_endurance_30s_cmd8-5_t001` | completed | 2956345006 | True | False | 41.412 | 28.269 | 0.407 | 0.992 | 1.468 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 14 | 3.579 | 3.096 | 0.6187 | 7.63 | 0.4964 | 8.128 |
| vx_err_rms | 14 | 1.645 | 1.413 | 0.1293 | 4.862 | 0.1015 | 5.533 |
| pitch_abs_max | 14 | 0.1036 | 0.1252 | 0.01851 | 0.2012 | 0.01756 | 0.2147 |
| saturated_frac_worst_joint | 14 | 0.4071 | 0.3869 | 0 | 0.8609 | 0 | 0.8746 |
| energy_J | 14 | 1.605e+04 | 1.57e+04 | 456.3 | 4.396e+04 | 436.2 | 5.437e+04 |
| action_score_mean_0_100 | 14 | 71.95 | 70.58 | 49.03 | 93.12 | 41.41 | 93.82 |
| action_score_p10_0_100 | 14 | 61.5 | 61.21 | 36.42 | 90.57 | 28.27 | 92.11 |
| mean_vx_body_mps | 14 | 3.581 | 3.097 | 0.6185 | 7.635 | 0.4962 | 8.131 |
| max_sustained_forward_2s_mps | 14 | 4.141 | 4.004 | 0.8399 | 8.353 | 0.8397 | 8.733 |
| cot_abs | 14 | 0.6305 | 0.6462 | 0.2127 | 1.056 | 0.2005 | 1.175 |
| cot_positive | 14 | 0.4647 | 0.46 | 0.1826 | 0.7606 | 0.176 | 0.8738 |
| cot_signed | 14 | 0.2988 | 0.283 | 0.1525 | 0.4653 | 0.1515 | 0.573 |
| time_to_80pct_command_s | 11 | 2.012 | 1.81 | 0.7025 | 3.727 | 0.48 | 4.615 |
| max_command_overspeed_mps | 14 | 0.4115 | 0.1617 | 0 | 1.436 | 0 | 1.672 |
