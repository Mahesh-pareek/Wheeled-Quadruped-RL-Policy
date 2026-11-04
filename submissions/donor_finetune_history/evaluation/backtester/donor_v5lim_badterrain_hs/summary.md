# Backtest: 20261104T143042Z

- Mode: **nominal**
- Started: 2026-11-04T14:30:42+00:00
- Cases: 36/36 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 36 completed (0.0%; 95% CI 0.0%–9.6%)

- Commands outside deploy.yaml bounds: 36; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/36 attempted (execution errors count as failures)
- Instrumented safety passes: 32/36
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 15447; unobserved final actions: 36; invalid-state rows: 0.
- Mean action outcome score: 66.380/100.
- Grades: GOOD 1171, WATCH 10375, POOR 3901.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 57.559 | 0.500 |
| Body stability | 87.771 | 0.250 |
| Action smoothness | 13.121 | 0.100 |
| Actuator headroom | 95.639 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| jerk | 7 | 0.0% | 4.090 m/s | 0.985 |
| payload | 4 | 0.0% | 4.020 m/s | 0.875 |
| terrain | 25 | 0.0% | 3.360 m/s | 0.990 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|
| potholes | fail | 0 / 3 | 0.0% | 0.0%–56.2% |
| rough | fail | 0 / 3 | 0.0% | 0.0%–56.2% |
| slope | fail | 0 / 3 | 0.0% | 0.0%–56.2% |
| steps | fail | 0 / 3 | 0.0% | 0.0%–56.2% |
| surface | fail | 0 / 7 | 0.0% | 0.0%–35.4% |
| transition | fail | 0 / 3 | 0.0% | 0.0%–56.2% |
| uneven | fail | 0 / 3 | 0.0% | 0.0%–56.2% |

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 8 |
| safety:self_collision | 4 |
| terrain_coverage_exit | 16 |
| tracking_tolerance_exceeded | 36 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 4 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_bt_terrain_uneven_holdout_s731_2_0kg_t001` | completed | 3711727052 | True | False | 71.684 | 61.811 | 0.240 | 0.866 | 0.400 |
| `0002_bt_terrain_uneven_holdout_s731_3-5_5kg_t001` | completed | 1782710595 | True | False | 68.531 | 56.930 | 0.265 | 0.906 | 0.936 |
| `0003_bt_terrain_uneven_holdout_s731_5_2kg_t001` | completed | 4177052546 | True | False | 62.501 | 52.028 | 0.301 | 0.939 | 1.856 |
| `0004_bt_competition_rough_long_holdout_2_2kg_t001` | completed | 469643935 | True | False | 72.261 | 61.406 | 0.270 | 1.024 | 0.408 |
| `0005_bt_competition_rough_long_holdout_3-5_0kg_t001` | completed | 3665180280 | False | False | 58.185 | 53.470 | n/a | n/a | 2.553 |
| `0006_bt_competition_rough_long_holdout_5_5kg_t001` | completed | 3733960075 | True | False | 63.417 | 55.192 | 0.316 | 1.084 | 2.469 |
| `0007_bt_concave_potholes_h14_2_0kg_t001` | completed | 913955803 | True | False | 71.569 | 61.130 | 0.291 | 1.082 | 0.479 |
| `0008_bt_concave_potholes_h14_3-5_2kg_t001` | completed | 2736492965 | True | False | 65.091 | 55.316 | 0.379 | 1.242 | 1.344 |
| `0009_bt_concave_potholes_h14_5_0kg_t001` | completed | 2988347263 | True | False | 61.109 | 54.537 | 0.466 | 1.350 | 2.699 |
| `0010_bt_stairs_h10_2_0kg_t001` | completed | 401992245 | False | False | 65.687 | 56.927 | n/a | n/a | 0.940 |
| `0011_bt_stairs_h10_3_2kg_t001` | completed | 2583330418 | False | False | 55.727 | 44.703 | n/a | n/a | 2.340 |
| `0012_bt_stairs_h10_4_0kg_t001` | completed | 3946977598 | False | False | 52.940 | 39.911 | n/a | n/a | 3.204 |
| `0013_bt_surface_gravel_s735_4_2kg_t001` | completed | 671799095 | True | False | 63.736 | 51.661 | 0.315 | 0.966 | 1.166 |
| `0014_bt_surface_sand_s736_3_0kg_t001` | completed | 2616862400 | True | False | 69.487 | 60.960 | 0.313 | 0.922 | 1.031 |
| `0015_bt_surface_mud_s737_3_5kg_t001` | completed | 1097875210 | True | False | 71.696 | 63.767 | 0.288 | 0.797 | 0.964 |
| `0016_bt_surface_wet_grass_s738_5_0kg_t001` | completed | 3450911784 | True | False | 66.599 | 56.949 | 0.328 | 1.008 | 1.524 |
| `0017_bt_surface_dirt_s734_5_2kg_t001` | completed | 3960681735 | True | False | 66.725 | 57.334 | 0.320 | 0.957 | 1.797 |
| `0018_bt_surface_grass_s733_4-5_5kg_t001` | completed | 2641772796 | True | False | 68.186 | 58.547 | 0.272 | 0.826 | 1.375 |
| `0019_bt_surface_wet_marble_s27_4_0kg_t001` | completed | 1897103339 | True | False | 64.219 | 54.979 | 0.446 | 1.367 | 1.805 |
| `0020_bt_transition_pavement_gravel_s731_5_0kg_t001` | completed | 3332403067 | True | False | 62.863 | 53.982 | 0.375 | 1.142 | 2.187 |
| `0021_bt_transition_grass_wet_marble_s22_4_2kg_t001` | completed | 2235574338 | True | False | 69.632 | 59.614 | 0.287 | 0.920 | 1.114 |
| `0022_bt_transition_grass_wet_grass_s733_4-5_5kg_t001` | completed | 3110601121 | True | False | 68.333 | 59.375 | 0.273 | 0.827 | 1.348 |
| `0023_bt_competition_slope_up_12_3_2kg_t001` | completed | 1901056188 | True | False | 55.827 | 47.149 | 0.229 | 0.942 | 1.814 |
| `0024_bt_competition_slope_down_12_4_0kg_t001` | completed | 3131953025 | True | False | 44.078 | 34.983 | 0.153 | 0.840 | 2.472 |
| `0025_bt_slope_grass_up_12p0_2-5_5kg_t001` | completed | 3887437895 | True | False | 60.581 | 53.603 | 0.184 | 0.778 | 1.318 |
| `0026_bt_payload_5kg_asym_3-5_t001` | completed | 3652113517 | True | False | 72.542 | 61.693 | 0.237 | 0.901 | 0.645 |
| `0027_bt_payload_5kg_highcom_5_t001` | completed | 3304333474 | True | False | 69.328 | 59.997 | 0.231 | 0.911 | 1.550 |
| `0028_bt_payload_5kg_lowgrip_4_t001` | completed | 2718586047 | True | False | 72.869 | 62.509 | 0.218 | 0.839 | 0.904 |
| `0029_bt_payload_5kg_grip_drop_4-5_t001` | completed | 3097303066 | True | False | 70.546 | 61.004 | 0.218 | 0.849 | 1.115 |
| `0030_bt_push_lateral_3-5_2kg_t001` | completed | 1363158044 | True | False | 70.556 | 59.685 | 0.257 | 0.948 | 0.743 |
| `0031_bt_push_lateral_5_0kg_t001` | completed | 1535056429 | True | False | 65.977 | 55.683 | 0.295 | 1.027 | 1.356 |
| `0032_bt_push_frontal_4_0kg_t001` | completed | 4009775163 | True | False | 67.491 | 56.137 | 0.300 | 1.041 | 0.880 |
| `0033_bt_push_double_4_5kg_t001` | completed | 1662580783 | True | False | 69.435 | 57.821 | 0.240 | 0.919 | 0.970 |
| `0034_bt_push_lateral_uneven_3_2kg_t001` | completed | 91353574 | True | False | 66.786 | 56.097 | 0.255 | 0.847 | 0.897 |
| `0035_bt_cmd_sprint_stop_sprint_2kg_t001` | completed | 1762789896 | True | False | 69.441 | 55.560 | 0.314 | 1.090 | 2.012 |
| `0036_bt_cmd_swerve_4-5_0kg_t001` | completed | 3407873870 | True | False | 62.358 | 51.999 | 0.295 | 1.023 | 1.079 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 36 | 3.033 | 3.323 | 0.9793 | 4.036 | 0.8252 | 6.053 |
| vx_err_rms | 36 | 1.436 | 1.331 | 0.4609 | 2.59 | 0.4002 | 3.204 |
| pitch_abs_max | 36 | 0.1508 | 0.1254 | 0.08718 | 0.2968 | 0.06146 | 0.5574 |
| saturated_frac_worst_joint | 36 | 0.49 | 0.5564 | 0.2061 | 0.6107 | 0.1636 | 0.6771 |
| energy_J | 36 | 6640 | 5988 | 696.9 | 1.349e+04 | 386.5 | 1.594e+04 |
| action_score_mean_0_100 | 36 | 65.5 | 66.76 | 55.03 | 72.33 | 44.08 | 72.87 |
| action_score_p10_0_100 | 36 | 55.68 | 56.53 | 43.5 | 61.99 | 34.98 | 63.77 |
| mean_vx_body_mps | 36 | 3.037 | 3.326 | 0.99 | 4.04 | 0.8241 | 6.058 |
| max_sustained_forward_2s_mps | 36 | 3.575 | 4.075 | 0 | 5.109 | 0 | 6.784 |
| cot_abs | 32 | 0.9743 | 0.9405 | 0.8129 | 1.291 | 0.7778 | 1.367 |
| cot_positive | 32 | 0.6305 | 0.6103 | 0.5139 | 0.8537 | 0.4809 | 0.9084 |
| cot_signed | 32 | 0.2866 | 0.2874 | 0.2025 | 0.4093 | 0.1533 | 0.4663 |
| time_to_80pct_command_s | 32 | 2.087 | 1.93 | 0.6975 | 4.901 | 0.615 | 7.27 |
| max_command_overspeed_mps | 36 | 0.4545 | 0.2016 | 0 | 2.188 | 0 | 2.973 |
