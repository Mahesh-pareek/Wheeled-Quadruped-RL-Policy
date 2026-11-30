# Backtest: 20261130T185739Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 18/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13600; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 55.769/100.
- Grades: GOOD 24, WATCH 5076, POOR 8500.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 38.610 | 0.500 |
| Body stability | 82.045 | 0.250 |
| Action smoothness | 17.318 | 0.100 |
| Actuator headroom | 94.805 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 7.585 m/s | 0.922 |
| speed_terrain | 19 | 0.0% | 6.091 m/s | 0.971 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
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
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 55.757 | 43.902 | 0.362 | 1.045 | 3.448 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 57.458 | 43.554 | 0.284 | 0.799 | 3.766 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 53.833 | 40.517 | 0.355 | 1.024 | 3.513 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | False | False | 51.255 | 33.677 | n/a | n/a | 5.510 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 55.495 | 39.775 | 0.349 | 0.985 | 3.680 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | False | False | 50.246 | 37.867 | n/a | n/a | 4.151 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 54.837 | 42.653 | 0.368 | 1.006 | 3.938 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | False | False | 51.845 | 37.311 | n/a | n/a | 5.326 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 60.297 | 44.043 | 0.311 | 0.796 | 4.849 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 59.737 | 45.096 | 0.357 | 0.878 | 4.487 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 57.155 | 45.240 | 0.351 | 0.966 | 3.580 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 56.209 | 44.710 | 0.357 | 1.000 | 3.517 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 57.687 | 45.934 | 0.359 | 0.994 | 3.700 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | False | 69.493 | 57.139 | 0.304 | 0.758 | 0.817 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 60.808 | 50.620 | 0.343 | 0.969 | 2.025 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 51.950 | 41.736 | 0.266 | 0.856 | 3.135 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 57.512 | 45.934 | 0.464 | 1.158 | 4.127 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 51.949 | 40.811 | 0.322 | 0.920 | 3.659 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 51.391 | 38.679 | 0.374 | 1.087 | 3.686 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 53.704 | 38.546 | 0.400 | 1.090 | 4.698 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 52.712 | 41.474 | 0.376 | 1.046 | 3.867 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.59 | 4.947 | 3.227 | 5.576 | 2.656 | 5.606 |
| vx_err_rms | 21 | 3.785 | 3.7 | 2.025 | 5.326 | 0.8168 | 5.51 |
| pitch_abs_max | 21 | 0.2846 | 0.2958 | 0.1791 | 0.3483 | 0.1649 | 0.4096 |
| saturated_frac_worst_joint | 21 | 0.4827 | 0.5044 | 0.2201 | 0.6224 | 0.04703 | 0.6398 |
| energy_J | 21 | 1.436e+04 | 1.227e+04 | 3331 | 2.482e+04 | 2601 | 2.865e+04 |
| action_score_mean_0_100 | 21 | 55.78 | 55.49 | 51.25 | 60.81 | 50.25 | 69.49 |
| action_score_p10_0_100 | 21 | 42.82 | 42.65 | 37.31 | 50.62 | 33.68 | 57.14 |
| mean_vx_body_mps | 21 | 4.596 | 4.949 | 3.235 | 5.583 | 2.661 | 5.61 |
| max_sustained_forward_2s_mps | 21 | 6.233 | 6.79 | 4.077 | 7.815 | 3.132 | 7.918 |
| cot_abs | 18 | 0.9655 | 0.9894 | 0.7901 | 1.101 | 0.7584 | 1.158 |
| cot_positive | 18 | 0.6578 | 0.6716 | 0.5401 | 0.7552 | 0.5314 | 0.811 |
| cot_signed | 18 | 0.3502 | 0.3559 | 0.2812 | 0.4097 | 0.2661 | 0.4639 |
| finish_cot_abs | 10 | 0.9846 | 1.006 | 0.7824 | 1.171 | 0.758 | 1.247 |
| finish_cot_signed | 10 | 0.3551 | 0.3589 | 0.2787 | 0.4499 | 0.2707 | 0.4993 |
| finish_100m_s | 8 | 20.66 | 20 | 18.54 | 23.25 | 18.14 | 23.8 |
| time_to_80pct_command_s | 15 | 3.541 | 2.923 | 1.428 | 7.05 | 0.8415 | 13.7 |
| max_command_overspeed_mps | 21 | 0.022 | 0 | 0 | 0.1761 | 0 | 0.2859 |
