# Backtest: 20261130T185739Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 16/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12831; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.466/100.
- Grades: GOOD 268, WATCH 6424, POOR 6139.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 47.315 | 0.500 |
| Body stability | 82.390 | 0.250 |
| Action smoothness | 14.607 | 0.100 |
| Actuator headroom | 98.336 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 7.100 m/s | 1.009 |
| speed_terrain | 19 | 10.5% | 6.085 m/s | 1.003 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 8 |
| safety:self_collision | 5 |
| terrain_coverage_exit | 5 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 5 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 61.929 | 52.643 | 0.345 | 1.086 | 3.066 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 61.891 | 53.915 | 0.275 | 0.932 | 3.387 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 57.547 | 47.000 | 0.345 | 1.063 | 3.087 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 60.362 | 49.533 | 0.346 | 1.033 | 4.104 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 58.128 | 47.326 | 0.321 | 1.047 | 2.842 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | False | False | 56.902 | 47.650 | n/a | n/a | 2.607 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | False | False | 57.071 | 45.784 | n/a | n/a | 7.183 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 59.981 | 50.778 | 0.321 | 0.829 | 4.329 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 63.404 | 54.187 | 0.307 | 0.861 | 4.575 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | False | False | 59.200 | 45.022 | n/a | n/a | 4.206 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 60.383 | 50.598 | 0.328 | 1.081 | 2.789 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 61.146 | 51.330 | 0.340 | 1.137 | 2.513 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 60.784 | 50.472 | 0.348 | 1.143 | 2.616 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 73.463 | 61.048 | 0.563 | 0.761 | 0.787 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 63.324 | 51.259 | 0.561 | 0.904 | 1.903 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | False | False | 57.315 | 46.601 | n/a | n/a | 2.544 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 60.911 | 52.715 | 0.418 | 1.189 | 3.948 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 55.715 | 45.697 | 0.304 | 0.982 | 3.116 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | False | False | 60.843 | 48.328 | n/a | n/a | 3.680 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 66.772 | 46.732 | 0.348 | 0.938 | 3.782 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 55.796 | 42.880 | 0.338 | 1.070 | 3.110 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.955 | 5.407 | 2.769 | 6.401 | 1.351 | 6.574 |
| vx_err_rms | 21 | 3.342 | 3.11 | 1.903 | 4.575 | 0.7875 | 7.183 |
| pitch_abs_max | 21 | 0.189 | 0.1763 | 0.1429 | 0.2535 | 0.1403 | 0.3164 |
| saturated_frac_worst_joint | 21 | 0.2399 | 0.2163 | 0.176 | 0.4396 | 0.108 | 0.4972 |
| energy_J | 21 | 1.608e+04 | 1.705e+04 | 2588 | 2.793e+04 | 352.8 | 2.979e+04 |
| action_score_mean_0_100 | 21 | 60.61 | 60.38 | 55.8 | 66.77 | 55.72 | 73.46 |
| action_score_p10_0_100 | 21 | 49.6 | 49.53 | 45.02 | 54.19 | 42.88 | 61.05 |
| mean_vx_body_mps | 21 | 4.962 | 5.41 | 2.775 | 6.405 | 1.391 | 6.581 |
| max_sustained_forward_2s_mps | 21 | 6.181 | 6.705 | 3.275 | 7.638 | 0 | 7.927 |
| cot_abs | 16 | 1.004 | 1.04 | 0.8123 | 1.155 | 0.7612 | 1.189 |
| cot_positive | 16 | 0.6833 | 0.6967 | 0.5817 | 0.7602 | 0.5753 | 0.8033 |
| cot_signed | 16 | 0.3631 | 0.3427 | 0.2969 | 0.5612 | 0.2753 | 0.5634 |
| finish_cot_abs | 9 | 1.051 | 1.098 | 0.8208 | 1.236 | 0.7627 | 1.272 |
| finish_cot_signed | 9 | 0.3958 | 0.349 | 0.2964 | 0.5639 | 0.281 | 0.5646 |
| finish_100m_s | 7 | 18.2 | 17.71 | 16.02 | 21.63 | 15.83 | 22.81 |
| time_to_80pct_command_s | 16 | 3.981 | 3.051 | 1.3 | 9.048 | 0.5865 | 10.4 |
| max_command_overspeed_mps | 21 | 0.03465 | 0 | 0 | 0 | 0 | 0.7277 |
