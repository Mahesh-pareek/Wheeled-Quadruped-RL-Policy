# Backtest: 20261130T185639Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 20/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13831; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 58.606/100.
- Grades: GOOD 175, WATCH 5760, POOR 7896.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 44.619 | 0.500 |
| Body stability | 81.367 | 0.250 |
| Action smoothness | 18.269 | 0.100 |
| Actuator headroom | 94.183 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.493 m/s | 0.827 |
| speed_terrain | 19 | 0.0% | 6.222 m/s | 0.908 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 6 |
| safety:self_collision | 1 |
| terrain_coverage_exit | 8 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 60.715 | 52.905 | 0.370 | 0.913 | 2.836 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 59.480 | 50.891 | 0.294 | 0.741 | 3.011 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 57.517 | 47.236 | 0.345 | 0.862 | 3.087 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 56.595 | 48.572 | 0.348 | 0.897 | 3.203 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 55.984 | 46.451 | 0.343 | 0.861 | 3.068 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 58.719 | 47.576 | 0.293 | 0.758 | 3.173 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 55.069 | 44.491 | 0.434 | 1.000 | 3.914 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 56.112 | 47.597 | 0.336 | 0.876 | 3.075 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 55.443 | 47.235 | 0.304 | 0.767 | 3.325 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 54.880 | 45.271 | 0.347 | 0.876 | 3.121 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 60.060 | 51.725 | 0.360 | 0.899 | 2.789 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 60.635 | 52.715 | 0.370 | 0.913 | 2.841 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 59.375 | 51.128 | 0.369 | 0.912 | 2.820 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | False | False | 73.173 | 64.626 | n/a | n/a | 1.025 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 64.821 | 55.992 | 0.624 | 1.135 | 1.778 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 58.080 | 48.259 | 0.273 | 0.817 | 2.302 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 61.420 | 55.296 | 0.485 | 1.029 | 3.491 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 57.268 | 48.240 | 0.336 | 0.882 | 2.684 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 57.176 | 46.917 | 0.368 | 0.891 | 3.358 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 61.582 | 44.787 | 0.409 | 1.034 | 3.426 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 57.435 | 45.326 | 0.394 | 0.936 | 3.124 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.427 | 5.76 | 3.77 | 6.124 | 2.712 | 6.647 |
| vx_err_rms | 21 | 2.926 | 3.075 | 1.778 | 3.491 | 1.025 | 3.914 |
| pitch_abs_max | 21 | 0.1528 | 0.1506 | 0.1211 | 0.1938 | 0.1171 | 0.2031 |
| saturated_frac_worst_joint | 21 | 0.9649 | 0.9996 | 0.6644 | 0.9997 | 0.6077 | 0.9998 |
| energy_J | 21 | 1.564e+04 | 1.69e+04 | 3916 | 2.216e+04 | 1184 | 2.503e+04 |
| action_score_mean_0_100 | 21 | 59.12 | 58.08 | 55.07 | 64.82 | 54.88 | 73.17 |
| action_score_p10_0_100 | 21 | 49.68 | 48.24 | 44.79 | 55.99 | 44.49 | 64.63 |
| mean_vx_body_mps | 21 | 5.433 | 5.765 | 3.771 | 6.128 | 2.725 | 6.652 |
| max_sustained_forward_2s_mps | 21 | 6.248 | 6.528 | 4.781 | 6.752 | 2.915 | 7.23 |
| cot_abs | 20 | 0.8998 | 0.8938 | 0.7574 | 1.039 | 0.7414 | 1.135 |
| cot_positive | 20 | 0.635 | 0.6258 | 0.5255 | 0.7632 | 0.5179 | 0.8791 |
| cot_signed | 20 | 0.3702 | 0.354 | 0.2925 | 0.4924 | 0.273 | 0.6237 |
| finish_cot_abs | 10 | 0.9319 | 0.9237 | 0.7805 | 1.111 | 0.7414 | 1.136 |
| finish_cot_signed | 10 | 0.3901 | 0.3698 | 0.2847 | 0.5731 | 0.2768 | 0.6247 |
| finish_100m_s | 9 | 17.35 | 17.09 | 15.95 | 19.33 | 15.24 | 20.45 |
| time_to_80pct_command_s | 10 | 5.573 | 6.695 | 0.901 | 8.483 | 0.609 | 8.778 |
| max_command_overspeed_mps | 21 | 0.06946 | 0 | 0 | 0.6223 | 0 | 0.8364 |
