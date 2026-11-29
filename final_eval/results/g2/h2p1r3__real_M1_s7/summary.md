# Backtest: 20261129T083620Z

- Mode: **nominal**
- Started: 2026-11-29T08:36:20+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12189; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 50.141/100.
- Grades: GOOD 74, WATCH 2332, POOR 9783.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 28.888 | 0.500 |
| Body stability | 79.408 | 0.250 |
| Action smoothness | 10.700 | 0.100 |
| Actuator headroom | 98.497 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 7.013 m/s | 0.879 |
| speed_terrain | 19 | 10.5% | 6.976 m/s | 0.943 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 7 |
| terrain_coverage_exit | 10 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 49.432 | 38.813 | 0.302 | 0.947 | 2.687 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 47.251 | 37.852 | 0.235 | 0.812 | 2.796 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 46.442 | 35.522 | 0.330 | 0.940 | 2.723 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 47.240 | 36.151 | 0.344 | 1.035 | 3.533 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 48.701 | 35.632 | 0.344 | 0.945 | 2.959 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 46.506 | 35.180 | 0.247 | 0.768 | 2.837 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 47.942 | 35.051 | 0.361 | 1.009 | 3.190 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 50.709 | 37.226 | 0.313 | 0.958 | 3.593 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 50.957 | 37.112 | 0.291 | 0.881 | 3.959 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 47.554 | 34.443 | 0.324 | 0.926 | 2.839 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 50.763 | 39.201 | 0.305 | 0.952 | 2.870 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 48.220 | 36.877 | 0.318 | 0.983 | 2.716 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 52.551 | 38.288 | 0.319 | 0.955 | 3.074 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 72.508 | 60.228 | 0.562 | 0.763 | 0.791 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 63.644 | 51.695 | 0.568 | 0.920 | 1.922 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 50.305 | 37.577 | 0.228 | 0.856 | 2.413 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 50.192 | 38.584 | 0.408 | 1.091 | 3.327 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 49.869 | 39.936 | 0.299 | 0.962 | 2.835 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 45.838 | 34.910 | 0.318 | 0.970 | 3.036 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 48.960 | 37.581 | 0.360 | 1.061 | 3.718 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 54.214 | 43.115 | 0.342 | 0.944 | 3.434 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.679 | 5.968 | 3.441 | 6.546 | 2.796 | 6.626 |
| vx_err_rms | 21 | 2.917 | 2.87 | 1.922 | 3.718 | 0.7915 | 3.959 |
| pitch_abs_max | 21 | 0.2833 | 0.2874 | 0.2164 | 0.3483 | 0.1912 | 0.3521 |
| saturated_frac_worst_joint | 21 | 0.2002 | 0.1764 | 0.1573 | 0.4289 | 0.1549 | 0.4553 |
| energy_J | 21 | 1.529e+04 | 1.325e+04 | 3149 | 2.321e+04 | 2593 | 2.615e+04 |
| action_score_mean_0_100 | 21 | 50.94 | 49.43 | 46.44 | 63.64 | 45.84 | 72.51 |
| action_score_p10_0_100 | 21 | 39.09 | 37.58 | 34.91 | 51.7 | 34.44 | 60.23 |
| mean_vx_body_mps | 21 | 5.685 | 5.972 | 3.452 | 6.553 | 2.801 | 6.63 |
| max_sustained_forward_2s_mps | 21 | 6.979 | 7.295 | 4.102 | 7.911 | 3.336 | 8.035 |
| cot_abs | 21 | 0.937 | 0.9466 | 0.7677 | 1.061 | 0.7628 | 1.091 |
| cot_positive | 21 | 0.638 | 0.6369 | 0.5234 | 0.7436 | 0.5075 | 0.7495 |
| cot_signed | 21 | 0.3389 | 0.3188 | 0.2347 | 0.562 | 0.2276 | 0.5675 |
| finish_cot_abs | 10 | 0.9314 | 0.9516 | 0.7863 | 1.059 | 0.7644 | 1.121 |
| finish_cot_signed | 10 | 0.3569 | 0.3111 | 0.2315 | 0.5666 | 0.2288 | 0.5693 |
| finish_100m_s | 8 | 16.82 | 16.47 | 15.53 | 18.66 | 15.16 | 19.17 |
| time_to_80pct_command_s | 20 | 3.911 | 4.371 | 1.496 | 5.574 | 0.588 | 5.822 |
| max_command_overspeed_mps | 21 | 0.03811 | 0 | 0 | 0.0383 | 0 | 0.762 |
