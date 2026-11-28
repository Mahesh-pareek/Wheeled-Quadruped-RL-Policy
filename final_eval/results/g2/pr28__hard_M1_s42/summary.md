# Backtest: 20261128T205757Z

- Mode: **nominal**
- Started: 2026-11-28T20:57:57+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 16/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 15534; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 61.126/100.
- Grades: GOOD 492, WATCH 7961, POOR 7081.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 45.023 | 0.500 |
| Body stability | 85.729 | 0.250 |
| Action smoothness | 24.146 | 0.100 |
| Actuator headroom | 98.448 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.411 m/s | 0.987 |
| speed_terrain | 19 | 5.3% | 5.379 m/s | 0.860 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 11 |
| insufficient_progress | 11 |
| safety:self_collision | 5 |
| terrain_coverage_exit | 6 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 5 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 61.108 | 51.885 | 0.339 | 0.987 | 4.118 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | False | False | 62.032 | 52.781 | n/a | n/a | 4.256 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | False | False | 58.790 | 48.827 | n/a | n/a | 4.267 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 57.849 | 49.321 | 0.297 | 0.857 | 4.298 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 57.892 | 48.574 | 0.314 | 0.826 | 3.974 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 58.491 | 48.329 | 0.259 | 0.730 | 4.271 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 60.697 | 51.787 | 0.331 | 0.856 | 4.117 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | False | False | 57.580 | 50.843 | n/a | n/a | 4.486 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 63.231 | 54.565 | 0.264 | 0.774 | 4.699 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 60.053 | 50.820 | 0.288 | 0.661 | 4.362 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | False | False | 63.427 | 55.455 | n/a | n/a | 4.664 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 61.473 | 52.383 | 0.337 | 0.982 | 4.107 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 61.547 | 52.538 | 0.329 | 0.965 | 4.081 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 70.074 | 58.082 | 0.572 | 0.793 | 0.824 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 61.553 | 48.951 | 0.562 | 0.922 | 1.950 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 59.609 | 48.536 | 0.253 | 0.832 | 3.544 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 60.724 | 54.185 | 0.421 | 1.074 | 4.737 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | False | False | 57.208 | 47.089 | n/a | n/a | 4.063 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 69.853 | 48.184 | 0.294 | 0.925 | 2.894 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 64.985 | 47.679 | 0.293 | 0.769 | 3.914 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 60.179 | 47.405 | 0.345 | 0.928 | 4.439 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.108 | 4.369 | 2.783 | 4.752 | 2.549 | 5.116 |
| vx_err_rms | 21 | 3.908 | 4.118 | 1.95 | 4.699 | 0.8241 | 4.737 |
| pitch_abs_max | 21 | 0.2043 | 0.2017 | 0.1727 | 0.2658 | 0.1574 | 0.3187 |
| saturated_frac_worst_joint | 21 | 0.2006 | 0.175 | 0.1003 | 0.4355 | 0.075 | 0.4625 |
| energy_J | 21 | 1.301e+04 | 1.018e+04 | 3158 | 2.448e+04 | 2702 | 2.747e+04 |
| action_score_mean_0_100 | 21 | 61.35 | 60.72 | 57.58 | 69.85 | 57.21 | 70.07 |
| action_score_p10_0_100 | 21 | 50.87 | 50.82 | 47.41 | 55.46 | 47.09 | 58.08 |
| mean_vx_body_mps | 21 | 4.112 | 4.371 | 2.788 | 4.759 | 2.549 | 5.119 |
| max_sustained_forward_2s_mps | 21 | 5.382 | 5.448 | 4.047 | 6.292 | 3.385 | 6.317 |
| cot_abs | 16 | 0.8675 | 0.8563 | 0.7128 | 1.009 | 0.6611 | 1.074 |
| cot_positive | 16 | 0.6055 | 0.6013 | 0.4895 | 0.7436 | 0.4745 | 0.7472 |
| cot_signed | 16 | 0.3436 | 0.3213 | 0.2575 | 0.5649 | 0.2534 | 0.5723 |
| finish_cot_abs | 7 | 0.9741 | 1.004 | 0.8137 | 1.139 | 0.7956 | 1.179 |
| finish_cot_signed | 7 | 0.4156 | 0.3572 | 0.2859 | 0.5711 | 0.2607 | 0.5744 |
| finish_100m_s | 5 | 23.7 | 22.91 | 20.61 | 27.83 | 20.09 | 28.79 |
| time_to_80pct_command_s | 7 | 6.014 | 6.511 | 0.9515 | 12.34 | 0.5965 | 14.41 |
| max_command_overspeed_mps | 21 | 0.03975 | 0 | 0 | 0 | 0 | 0.8347 |
