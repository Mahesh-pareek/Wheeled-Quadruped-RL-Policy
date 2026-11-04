# Backtest: 20261104T180728Z

- Mode: **nominal**
- Started: 2026-11-04T18:07:28+00:00
- Cases: 36/36 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 36 completed (0.0%; 95% CI 0.0%–9.6%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/36 attempted (execution errors count as failures)
- Instrumented safety passes: 34/36
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 15838; unobserved final actions: 36; invalid-state rows: 0.
- Mean action outcome score: 64.426/100.
- Grades: GOOD 436, WATCH 11010, POOR 4392.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 53.806 | 0.500 |
| Body stability | 87.530 | 0.250 |
| Action smoothness | 14.846 | 0.100 |
| Actuator headroom | 94.374 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| jerk | 7 | 0.0% | 4.031 m/s | 1.043 |
| payload | 4 | 0.0% | 4.583 m/s | 0.904 |
| terrain | 25 | 0.0% | 3.796 m/s | 1.634 |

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
| insufficient_progress | 5 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 17 |
| tracking_tolerance_exceeded | 36 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_bt_terrain_uneven_holdout_s731_2_0kg_t001` | completed | 3711727052 | True | False | 70.688 | 60.973 | 0.273 | 0.962 | 0.460 |
| `0002_bt_terrain_uneven_holdout_s731_3-5_5kg_t001` | completed | 1782710595 | True | False | 67.312 | 56.547 | 0.299 | 0.960 | 0.923 |
| `0003_bt_terrain_uneven_holdout_s731_5_2kg_t001` | completed | 4177052546 | True | False | 61.940 | 51.894 | 0.366 | 1.103 | 1.668 |
| `0004_bt_competition_rough_long_holdout_2_2kg_t001` | completed | 469643935 | True | False | 71.932 | 63.213 | 0.257 | 0.997 | 0.432 |
| `0005_bt_competition_rough_long_holdout_3-5_0kg_t001` | completed | 3665180280 | True | False | 65.067 | 54.255 | 0.383 | 1.179 | 1.110 |
| `0006_bt_competition_rough_long_holdout_5_5kg_t001` | completed | 3733960075 | True | False | 62.936 | 54.227 | 0.360 | 1.145 | 2.175 |
| `0007_bt_concave_potholes_h14_2_0kg_t001` | completed | 913955803 | True | False | 70.869 | 63.348 | 0.278 | 1.069 | 0.502 |
| `0008_bt_concave_potholes_h14_3-5_2kg_t001` | completed | 2736492965 | True | False | 66.963 | 55.979 | 0.375 | 1.219 | 1.150 |
| `0009_bt_concave_potholes_h14_5_0kg_t001` | completed | 2988347263 | True | False | 60.221 | 49.932 | 0.478 | 1.500 | 2.318 |
| `0010_bt_stairs_h10_2_0kg_t001` | completed | 401992245 | True | False | 55.894 | 48.807 | 3.121 | 9.645 | 1.964 |
| `0011_bt_stairs_h10_3_2kg_t001` | completed | 2583330418 | True | False | 60.552 | 51.933 | 1.110 | 3.233 | 2.844 |
| `0012_bt_stairs_h10_4_0kg_t001` | completed | 3946977598 | True | False | 59.717 | 50.225 | 1.308 | 3.665 | 3.797 |
| `0013_bt_surface_gravel_s735_4_2kg_t001` | completed | 671799095 | True | False | 64.685 | 54.568 | 0.386 | 1.078 | 1.363 |
| `0014_bt_surface_sand_s736_3_0kg_t001` | completed | 2616862400 | True | False | 66.608 | 60.325 | 0.343 | 1.026 | 1.244 |
| `0015_bt_surface_mud_s737_3_5kg_t001` | completed | 1097875210 | True | False | 70.247 | 63.077 | 0.312 | 0.911 | 1.018 |
| `0016_bt_surface_wet_grass_s738_5_0kg_t001` | completed | 3450911784 | True | False | 63.316 | 53.900 | 0.433 | 1.165 | 1.844 |
| `0017_bt_surface_dirt_s734_5_2kg_t001` | completed | 3960681735 | True | False | 63.988 | 54.778 | 0.380 | 1.064 | 1.753 |
| `0018_bt_surface_grass_s733_4-5_5kg_t001` | completed | 2641772796 | True | False | 67.166 | 56.781 | 0.346 | 0.952 | 1.533 |
| `0019_bt_surface_wet_marble_s27_4_0kg_t001` | completed | 1897103339 | True | False | 65.171 | 55.865 | 0.404 | 1.177 | 1.493 |
| `0020_bt_transition_pavement_gravel_s731_5_0kg_t001` | completed | 3332403067 | False | False | 63.477 | 52.789 | n/a | n/a | 1.725 |
| `0021_bt_transition_grass_wet_marble_s22_4_2kg_t001` | completed | 2235574338 | True | False | 65.798 | 54.966 | 0.462 | 1.195 | 1.588 |
| `0022_bt_transition_grass_wet_grass_s733_4-5_5kg_t001` | completed | 3110601121 | True | False | 66.453 | 56.079 | 0.349 | 0.953 | 1.510 |
| `0023_bt_competition_slope_up_12_3_2kg_t001` | completed | 1901056188 | True | False | 54.904 | 42.981 | 0.366 | 1.088 | 1.239 |
| `0024_bt_competition_slope_down_12_4_0kg_t001` | completed | 3131953025 | True | False | 47.183 | 38.571 | 0.250 | 0.965 | 2.889 |
| `0025_bt_slope_grass_up_12p0_2-5_5kg_t001` | completed | 3887437895 | True | False | 57.326 | 44.780 | 0.341 | 0.958 | 0.847 |
| `0026_bt_payload_5kg_asym_3-5_t001` | completed | 3652113517 | True | False | 68.713 | 59.807 | 0.258 | 0.910 | 0.854 |
| `0027_bt_payload_5kg_highcom_5_t001` | completed | 3304333474 | True | False | 67.925 | 60.274 | 0.266 | 0.951 | 1.265 |
| `0028_bt_payload_5kg_lowgrip_4_t001` | completed | 2718586047 | True | False | 68.280 | 60.365 | 0.247 | 0.865 | 1.009 |
| `0029_bt_payload_5kg_grip_drop_4-5_t001` | completed | 3097303066 | True | False | 70.253 | 61.923 | 0.248 | 0.892 | 0.955 |
| `0030_bt_push_lateral_3-5_2kg_t001` | completed | 1363158044 | True | False | 67.125 | 58.525 | 0.285 | 0.962 | 1.052 |
| `0031_bt_push_lateral_5_0kg_t001` | completed | 1535056429 | True | False | 63.800 | 53.138 | 0.334 | 1.080 | 1.170 |
| `0032_bt_push_frontal_4_0kg_t001` | completed | 4009775163 | True | False | 66.322 | 57.361 | 0.335 | 1.061 | 0.960 |
| `0033_bt_push_double_4_5kg_t001` | completed | 1662580783 | True | False | 68.667 | 57.310 | 0.267 | 0.940 | 0.870 |
| `0034_bt_push_lateral_uneven_3_2kg_t001` | completed | 91353574 | False | False | 63.714 | 54.245 | n/a | n/a | 1.222 |
| `0035_bt_cmd_sprint_stop_sprint_2kg_t001` | completed | 1762789896 | True | False | 67.441 | 53.775 | 0.357 | 1.149 | 1.716 |
| `0036_bt_cmd_swerve_4-5_0kg_t001` | completed | 3407873870 | True | False | 61.316 | 50.887 | 0.330 | 1.067 | 0.992 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 36 | 3.256 | 3.57 | 0.2537 | 4.35 | 0.1316 | 6.432 |
| vx_err_rms | 36 | 1.429 | 1.242 | 0.4913 | 2.855 | 0.4323 | 3.797 |
| pitch_abs_max | 36 | 0.161 | 0.1262 | 0.09557 | 0.3845 | 0.08768 | 0.4348 |
| saturated_frac_worst_joint | 36 | 0.4773 | 0.5164 | 0.1648 | 0.6769 | 0.1338 | 0.6793 |
| energy_J | 36 | 7586 | 5582 | 1329 | 1.574e+04 | 1143 | 1.945e+04 |
| action_score_mean_0_100 | 36 | 64.55 | 65.48 | 55.65 | 70.73 | 47.18 | 71.93 |
| action_score_p10_0_100 | 36 | 54.96 | 54.87 | 44.33 | 63.11 | 38.57 | 63.35 |
| mean_vx_body_mps | 36 | 3.261 | 3.574 | 0.2536 | 4.353 | 0.131 | 6.438 |
| max_sustained_forward_2s_mps | 36 | 3.929 | 4.388 | 0.8124 | 5.105 | 0 | 7.265 |
| cot_abs | 34 | 1.444 | 1.066 | 0.9036 | 3.385 | 0.8648 | 9.645 |
| cot_positive | 34 | 0.9558 | 0.6983 | 0.5788 | 2.282 | 0.556 | 6.383 |
| cot_signed | 34 | 0.4679 | 0.3448 | 0.2493 | 1.179 | 0.2472 | 3.121 |
| time_to_80pct_command_s | 34 | 1.678 | 1.56 | 0.5315 | 2.952 | 0.415 | 7.815 |
| max_command_overspeed_mps | 36 | 0.7119 | 0.5895 | 0 | 1.718 | 0 | 3.446 |
