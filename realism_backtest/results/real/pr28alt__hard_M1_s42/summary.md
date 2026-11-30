# Backtest: 20261130T185619Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:19+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14677; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.469/100.
- Grades: GOOD 212, WATCH 7329, POOR 7136.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 44.601 | 0.500 |
| Body stability | 86.452 | 0.250 |
| Action smoothness | 17.389 | 0.100 |
| Actuator headroom | 98.775 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.425 m/s | 0.813 |
| speed_terrain | 19 | 10.5% | 5.658 m/s | 0.873 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 9 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 63.624 | 56.279 | 0.334 | 0.962 | 3.587 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 57.696 | 52.753 | 0.236 | 0.664 | 3.603 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 57.485 | 46.934 | 0.300 | 0.814 | 3.514 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 59.238 | 51.948 | 0.300 | 0.914 | 4.221 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 57.770 | 47.604 | 0.293 | 0.794 | 3.368 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 58.267 | 49.122 | 0.237 | 0.678 | 3.559 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 57.546 | 46.829 | 0.314 | 0.823 | 3.638 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 60.469 | 52.523 | 0.294 | 0.902 | 4.065 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 61.255 | 55.254 | 0.272 | 0.751 | 4.446 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 56.642 | 47.651 | 0.287 | 0.781 | 3.401 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 63.409 | 56.140 | 0.326 | 0.942 | 3.565 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 63.551 | 55.988 | 0.336 | 0.967 | 3.600 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 63.229 | 55.934 | 0.334 | 0.965 | 3.590 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 70.190 | 58.340 | 0.572 | 0.792 | 0.825 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 61.710 | 49.743 | 0.569 | 0.928 | 1.946 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 59.791 | 50.414 | 0.241 | 0.779 | 3.141 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 59.591 | 54.147 | 0.441 | 1.071 | 4.352 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 55.488 | 49.203 | 0.304 | 0.919 | 3.353 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 57.206 | 46.675 | 0.283 | 0.822 | 3.620 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 64.501 | 44.851 | 0.319 | 0.990 | 3.751 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 60.498 | 51.806 | 0.353 | 0.962 | 3.870 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.725 | 4.998 | 3.029 | 5.448 | 2.769 | 5.513 |
| vx_err_rms | 21 | 3.477 | 3.59 | 1.946 | 4.352 | 0.8245 | 4.446 |
| pitch_abs_max | 21 | 0.1712 | 0.1674 | 0.124 | 0.2278 | 0.07672 | 0.3179 |
| saturated_frac_worst_joint | 21 | 0.2389 | 0.2275 | 0.1691 | 0.4208 | 0.102 | 0.453 |
| energy_J | 21 | 1.395e+04 | 1.077e+04 | 3168 | 2.373e+04 | 2698 | 2.663e+04 |
| action_score_mean_0_100 | 21 | 60.44 | 59.79 | 56.64 | 64.5 | 55.49 | 70.19 |
| action_score_p10_0_100 | 21 | 51.44 | 51.81 | 46.68 | 56.28 | 44.85 | 58.34 |
| mean_vx_body_mps | 21 | 4.729 | 5.001 | 3.029 | 5.455 | 2.774 | 5.516 |
| max_sustained_forward_2s_mps | 21 | 5.636 | 5.603 | 4.1 | 6.716 | 3.366 | 6.744 |
| cot_abs | 21 | 0.8675 | 0.9017 | 0.6781 | 0.9895 | 0.6637 | 1.071 |
| cot_positive | 21 | 0.5991 | 0.6071 | 0.4575 | 0.7485 | 0.4499 | 0.756 |
| cot_signed | 21 | 0.3307 | 0.304 | 0.2369 | 0.5693 | 0.2362 | 0.5722 |
| finish_cot_abs | 10 | 0.9309 | 0.9755 | 0.7313 | 1.095 | 0.6797 | 1.152 |
| finish_cot_signed | 10 | 0.381 | 0.3421 | 0.2436 | 0.5722 | 0.2419 | 0.5742 |
| finish_100m_s | 8 | 20.98 | 20.53 | 19.14 | 24.15 | 18.5 | 25.71 |
| time_to_80pct_command_s | 7 | 5.322 | 6.324 | 0.9508 | 8.144 | 0.5965 | 8.606 |
| max_command_overspeed_mps | 21 | 0.03945 | 0 | 0 | 0 | 0 | 0.8285 |
