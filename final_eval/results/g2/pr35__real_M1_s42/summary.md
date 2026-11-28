# Backtest: 20261128T204359Z

- Mode: **nominal**
- Started: 2026-11-28T20:43:59+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 11442; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 51.314/100.
- Grades: GOOD 145, WATCH 2822, POOR 8475.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 33.019 | 0.500 |
| Body stability | 80.281 | 0.250 |
| Action smoothness | 11.639 | 0.100 |
| Actuator headroom | 90.467 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 8.921 m/s | 0.993 |
| speed_terrain | 19 | 0.0% | 7.557 m/s | 1.043 |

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
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 49.165 | 36.807 | 0.357 | 1.092 | 2.465 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 47.441 | 36.222 | 0.287 | 0.894 | 2.681 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 49.715 | 36.011 | 0.396 | 1.127 | 3.264 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 55.135 | 38.959 | 0.381 | 1.077 | 3.986 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 49.115 | 35.248 | 0.380 | 1.105 | 3.021 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 45.995 | 34.862 | 0.333 | 0.940 | 3.002 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 53.268 | 37.683 | 0.395 | 1.100 | 3.732 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 58.226 | 44.659 | 0.360 | 0.943 | 4.130 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 56.202 | 38.457 | 0.300 | 0.838 | 3.887 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 48.727 | 35.910 | 0.387 | 1.120 | 3.060 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 49.109 | 36.051 | 0.351 | 1.085 | 2.473 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 48.853 | 37.145 | 0.358 | 1.092 | 2.480 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 48.283 | 36.604 | 0.358 | 1.092 | 2.467 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | False | 72.595 | 63.829 | 0.305 | 0.698 | 0.771 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 60.842 | 51.937 | 0.344 | 0.915 | 1.955 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 46.295 | 32.980 | 0.277 | 0.980 | 2.691 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 50.594 | 39.502 | 0.460 | 1.249 | 2.820 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 43.964 | 34.249 | 0.341 | 1.068 | 2.471 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 47.298 | 34.993 | 0.378 | 1.165 | 3.492 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 59.880 | 38.934 | 0.422 | 1.137 | 4.078 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 51.818 | 37.696 | 0.362 | 1.075 | 3.153 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 6.074 | 6.542 | 3.41 | 7.61 | 2.694 | 8.466 |
| vx_err_rms | 21 | 2.956 | 3.002 | 1.955 | 4.078 | 0.7706 | 4.13 |
| pitch_abs_max | 21 | 0.2355 | 0.2254 | 0.1803 | 0.3063 | 0.1408 | 0.318 |
| saturated_frac_worst_joint | 21 | 0.5376 | 0.5724 | 0.2049 | 0.6424 | 0.06924 | 0.6438 |
| energy_J | 21 | 1.687e+04 | 1.427e+04 | 3153 | 2.564e+04 | 2396 | 2.954e+04 |
| action_score_mean_0_100 | 21 | 52.02 | 49.17 | 46 | 60.84 | 43.96 | 72.59 |
| action_score_p10_0_100 | 21 | 38.99 | 36.81 | 34.25 | 51.94 | 32.98 | 63.83 |
| mean_vx_body_mps | 21 | 6.081 | 6.552 | 3.41 | 7.617 | 2.7 | 8.473 |
| max_sustained_forward_2s_mps | 21 | 7.687 | 8.437 | 4.24 | 9.217 | 3.069 | 10.3 |
| cot_abs | 21 | 1.038 | 1.085 | 0.8383 | 1.165 | 0.6985 | 1.249 |
| cot_positive | 21 | 0.6982 | 0.7247 | 0.5693 | 0.7793 | 0.5019 | 0.8543 |
| cot_signed | 21 | 0.3586 | 0.3584 | 0.2865 | 0.4216 | 0.2767 | 0.4599 |
| finish_cot_abs | 10 | 1.029 | 1.096 | 0.7898 | 1.21 | 0.6987 | 1.287 |
| finish_cot_signed | 10 | 0.3481 | 0.3527 | 0.2834 | 0.4254 | 0.279 | 0.4742 |
| finish_100m_s | 8 | 13.71 | 13.53 | 12.44 | 15.48 | 11.9 | 16.31 |
| time_to_80pct_command_s | 19 | 3.056 | 3.035 | 1.496 | 4.8 | 0.8205 | 5.498 |
| max_command_overspeed_mps | 21 | 0.4429 | 0.364 | 0 | 1.007 | 0 | 2.117 |
