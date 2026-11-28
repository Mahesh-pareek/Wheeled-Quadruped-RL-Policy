# Backtest: 20261128T204652Z

- Mode: **nominal**
- Started: 2026-11-28T20:46:52+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 19/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14016; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 58.339/100.
- Grades: GOOD 176, WATCH 5636, POOR 8204.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 44.075 | 0.500 |
| Body stability | 81.356 | 0.250 |
| Action smoothness | 18.333 | 0.100 |
| Actuator headroom | 94.196 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.493 m/s | 0.827 |
| speed_terrain | 19 | 0.0% | 6.215 m/s | 0.910 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 5 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 7 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 60.145 | 52.121 | 0.370 | 0.912 | 2.838 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 59.347 | 51.243 | 0.295 | 0.741 | 3.019 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 58.399 | 47.998 | 0.383 | 0.900 | 3.517 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 56.290 | 47.940 | 0.346 | 0.894 | 3.177 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 57.192 | 47.664 | 0.351 | 0.867 | 3.157 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 58.291 | 48.188 | 0.300 | 0.766 | 3.267 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 52.844 | 42.629 | 0.397 | 0.967 | 3.550 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 56.333 | 47.667 | 0.336 | 0.877 | 3.080 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 55.886 | 47.998 | 0.294 | 0.754 | 3.164 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 54.245 | 43.452 | 0.368 | 0.890 | 3.352 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 59.913 | 51.443 | 0.359 | 0.897 | 2.784 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 60.758 | 53.196 | 0.371 | 0.915 | 2.852 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 59.527 | 51.537 | 0.368 | 0.911 | 2.819 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | False | False | 73.176 | 64.628 | n/a | n/a | 1.026 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 64.857 | 56.491 | 0.627 | 1.139 | 1.774 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 57.677 | 47.642 | 0.273 | 0.818 | 2.304 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 61.055 | 54.733 | 0.486 | 1.028 | 3.487 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 57.627 | 48.884 | 0.333 | 0.881 | 2.669 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | False | False | 56.011 | 45.774 | n/a | n/a | 3.313 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 60.838 | 44.421 | 0.412 | 1.031 | 3.453 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 57.781 | 45.463 | 0.394 | 0.937 | 3.126 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.419 | 5.734 | 3.755 | 6.144 | 2.712 | 6.642 |
| vx_err_rms | 21 | 2.939 | 3.126 | 1.774 | 3.517 | 1.026 | 3.55 |
| pitch_abs_max | 21 | 0.1529 | 0.1517 | 0.1135 | 0.2057 | 0.1093 | 0.2242 |
| saturated_frac_worst_joint | 21 | 0.9648 | 0.9997 | 0.6782 | 0.9997 | 0.6077 | 0.9998 |
| energy_J | 21 | 1.584e+04 | 1.757e+04 | 3933 | 2.216e+04 | 1185 | 2.507e+04 |
| action_score_mean_0_100 | 21 | 58.96 | 58.29 | 54.25 | 64.86 | 52.84 | 73.18 |
| action_score_p10_0_100 | 21 | 49.58 | 48 | 43.45 | 56.49 | 42.63 | 64.63 |
| mean_vx_body_mps | 21 | 5.424 | 5.738 | 3.756 | 6.147 | 2.725 | 6.647 |
| max_sustained_forward_2s_mps | 21 | 6.241 | 6.518 | 4.712 | 6.787 | 2.915 | 7.226 |
| cot_abs | 19 | 0.9013 | 0.8973 | 0.7531 | 1.042 | 0.7412 | 1.139 |
| cot_positive | 19 | 0.6365 | 0.6288 | 0.5236 | 0.7696 | 0.5179 | 0.8831 |
| cot_signed | 19 | 0.3717 | 0.3681 | 0.2919 | 0.4997 | 0.2732 | 0.6275 |
| finish_cot_abs | 10 | 0.9337 | 0.9247 | 0.7813 | 1.116 | 0.741 | 1.142 |
| finish_cot_signed | 10 | 0.3908 | 0.3691 | 0.2851 | 0.5763 | 0.2774 | 0.6293 |
| finish_100m_s | 9 | 17.38 | 17.1 | 15.95 | 19.35 | 15.27 | 20.49 |
| time_to_80pct_command_s | 11 | 5.73 | 6.742 | 0.9565 | 9.086 | 0.649 | 9.371 |
| max_command_overspeed_mps | 21 | 0.06421 | 0 | 0 | 0.6153 | 0 | 0.7331 |
