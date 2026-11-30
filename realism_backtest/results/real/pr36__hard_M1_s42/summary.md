# Backtest: 20261130T185719Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:19+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 18/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13776; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.485/100.
- Grades: GOOD 10, WATCH 4884, POOR 8882.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 41.639 | 0.500 |
| Body stability | 79.611 | 0.250 |
| Action smoothness | 16.800 | 0.100 |
| Actuator headroom | 93.885 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.535 m/s | 0.836 |
| speed_terrain | 19 | 0.0% | 5.958 m/s | 0.921 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 10 |
| insufficient_progress | 4 |
| safety:self_collision | 3 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 3 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 60.927 | 53.117 | 0.375 | 0.923 | 2.792 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 58.711 | 49.642 | 0.302 | 0.749 | 2.992 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 54.271 | 43.912 | 0.350 | 0.874 | 3.046 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 53.330 | 42.845 | 0.367 | 0.916 | 3.282 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 53.696 | 45.022 | 0.372 | 0.905 | 3.344 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 56.924 | 47.033 | 0.285 | 0.752 | 2.916 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 51.301 | 41.694 | 0.416 | 0.992 | 3.650 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 48.784 | 37.623 | 0.394 | 0.953 | 3.585 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 52.076 | 41.099 | 0.341 | 0.818 | 3.747 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 52.063 | 42.233 | 0.362 | 0.897 | 3.267 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 60.368 | 51.967 | 0.366 | 0.908 | 2.758 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 60.030 | 51.775 | 0.378 | 0.925 | 2.831 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 60.427 | 53.019 | 0.377 | 0.926 | 2.806 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | False | False | 70.727 | 62.278 | n/a | n/a | 1.046 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | False | False | 62.811 | 54.273 | n/a | n/a | 2.425 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 58.447 | 47.481 | 0.281 | 0.824 | 2.297 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 60.132 | 52.827 | 0.493 | 1.040 | 3.471 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 54.216 | 44.319 | 0.355 | 0.912 | 2.802 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | False | False | 54.565 | 44.498 | n/a | n/a | 3.443 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 52.837 | 42.445 | 0.521 | 1.146 | 4.572 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 57.388 | 43.146 | 0.401 | 0.947 | 3.127 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.376 | 5.644 | 3.076 | 6.033 | 2.658 | 6.686 |
| vx_err_rms | 21 | 3.057 | 3.046 | 2.297 | 3.747 | 1.046 | 4.572 |
| pitch_abs_max | 21 | 0.1739 | 0.1708 | 0.1025 | 0.2414 | 0.0997 | 0.3821 |
| saturated_frac_worst_joint | 21 | 0.9824 | 0.9992 | 0.9801 | 0.9994 | 0.6704 | 0.9995 |
| energy_J | 21 | 1.604e+04 | 1.756e+04 | 1867 | 2.215e+04 | 1288 | 2.465e+04 |
| action_score_mean_0_100 | 21 | 56.86 | 56.92 | 51.3 | 62.81 | 48.78 | 70.73 |
| action_score_p10_0_100 | 21 | 47.25 | 45.02 | 41.1 | 54.27 | 37.62 | 62.28 |
| mean_vx_body_mps | 21 | 5.384 | 5.65 | 3.087 | 6.039 | 2.671 | 6.693 |
| max_sustained_forward_2s_mps | 21 | 6.013 | 6.478 | 2.892 | 6.773 | 0 | 7.309 |
| cot_abs | 18 | 0.9115 | 0.9139 | 0.7516 | 1.056 | 0.7487 | 1.146 |
| cot_positive | 18 | 0.6429 | 0.6398 | 0.5242 | 0.7767 | 0.5185 | 0.8335 |
| cot_signed | 18 | 0.3742 | 0.3693 | 0.2843 | 0.4975 | 0.2806 | 0.5206 |
| finish_cot_abs | 8 | 0.9162 | 0.9297 | 0.7775 | 1.028 | 0.7483 | 1.068 |
| finish_cot_signed | 8 | 0.3723 | 0.3741 | 0.2898 | 0.4651 | 0.2833 | 0.5067 |
| finish_100m_s | 8 | 17.12 | 16.99 | 15.66 | 18.97 | 15.09 | 19.84 |
| time_to_80pct_command_s | 11 | 5.905 | 6.567 | 0.9877 | 9.906 | 0.668 | 10.45 |
| max_command_overspeed_mps | 21 | 0.03852 | 0 | 0 | 0.1098 | 0 | 0.6991 |
