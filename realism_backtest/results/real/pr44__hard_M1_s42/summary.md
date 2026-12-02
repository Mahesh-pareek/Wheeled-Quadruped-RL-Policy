# Backtest: 20261130T185634Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:34+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 18/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12518; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 58.091/100.
- Grades: GOOD 391, WATCH 5333, POOR 6794.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 38.899 | 0.500 |
| Body stability | 84.391 | 0.250 |
| Action smoothness | 28.261 | 0.100 |
| Actuator headroom | 98.113 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 7.325 m/s | 0.757 |
| speed_terrain | 19 | 0.0% | 6.602 m/s | 0.763 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 9 |
| safety:self_collision | 3 |
| terrain_coverage_exit | 7 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 3 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 51.036 | 40.611 | 0.350 | 0.819 | 2.950 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 62.153 | 52.518 | 0.257 | 0.695 | 3.037 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 59.231 | 44.973 | 0.338 | 0.712 | 3.756 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 61.472 | 50.648 | 0.326 | 0.689 | 4.156 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 62.056 | 48.249 | 0.323 | 0.667 | 4.126 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 60.681 | 48.603 | 0.285 | 0.650 | 3.615 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 57.060 | 44.893 | 0.407 | 0.878 | 4.347 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | False | False | 60.805 | 47.437 | n/a | n/a | 4.617 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 62.517 | 50.738 | 0.301 | 0.729 | 3.959 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 61.604 | 50.105 | 0.351 | 0.718 | 4.139 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 52.795 | 41.557 | 0.337 | 0.805 | 2.899 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 56.310 | 43.977 | 0.340 | 0.802 | 2.879 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | False | False | 52.335 | 40.387 | n/a | n/a | 3.081 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | False | 81.870 | 64.920 | 0.467 | 0.595 | 0.885 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 66.738 | 52.809 | 0.536 | 0.838 | 2.236 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 59.415 | 45.564 | 0.252 | 0.686 | 2.999 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 55.866 | 46.232 | 0.452 | 0.963 | 3.608 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 45.534 | 37.525 | 0.324 | 0.818 | 2.796 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 63.180 | 38.328 | 0.363 | 0.873 | 3.394 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | False | False | 58.997 | 35.055 | n/a | n/a | 5.359 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 57.123 | 40.880 | 0.352 | 0.786 | 3.657 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.065 | 5.136 | 3.137 | 6.486 | 2.421 | 6.571 |
| vx_err_rms | 21 | 3.452 | 3.608 | 2.236 | 4.617 | 0.8853 | 5.359 |
| pitch_abs_max | 21 | 0.2279 | 0.2127 | 0.1949 | 0.2839 | 0.1897 | 0.3724 |
| saturated_frac_worst_joint | 21 | 0.4356 | 0.4462 | 0.3214 | 0.575 | 0.02254 | 0.5922 |
| energy_J | 21 | 1.174e+04 | 9940 | 2865 | 1.95e+04 | 2030 | 2.324e+04 |
| action_score_mean_0_100 | 21 | 59.47 | 59.41 | 51.04 | 66.74 | 45.53 | 81.87 |
| action_score_p10_0_100 | 21 | 46 | 45.56 | 37.52 | 52.81 | 35.06 | 64.92 |
| mean_vx_body_mps | 21 | 5.07 | 5.14 | 3.144 | 6.492 | 2.425 | 6.575 |
| max_sustained_forward_2s_mps | 21 | 6.671 | 7.136 | 4.145 | 8.211 | 2.802 | 8.614 |
| cot_abs | 18 | 0.7625 | 0.7573 | 0.6416 | 0.8909 | 0.595 | 0.9629 |
| cot_positive | 18 | 0.558 | 0.552 | 0.4689 | 0.6901 | 0.4675 | 0.7074 |
| cot_signed | 18 | 0.3534 | 0.3388 | 0.2566 | 0.4771 | 0.2519 | 0.5364 |
| finish_cot_abs | 9 | 0.7921 | 0.8122 | 0.6367 | 0.9457 | 0.5971 | 1.012 |
| finish_cot_signed | 9 | 0.3735 | 0.3441 | 0.2571 | 0.5116 | 0.2567 | 0.5362 |
| finish_100m_s | 7 | 16.61 | 16.06 | 15.63 | 19.3 | 15.6 | 20.5 |
| time_to_80pct_command_s | 17 | 3.854 | 4.067 | 2.075 | 4.921 | 1.051 | 4.933 |
| max_command_overspeed_mps | 21 | 0.1234 | 0 | 0 | 0.5819 | 0 | 0.9207 |
