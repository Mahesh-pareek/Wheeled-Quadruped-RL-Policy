# Backtest: 20261130T185719Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:19+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13684; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 59.860/100.
- Grades: GOOD 380, WATCH 6382, POOR 6922.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 42.245 | 0.500 |
| Body stability | 84.185 | 0.250 |
| Action smoothness | 29.315 | 0.100 |
| Actuator headroom | 98.398 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 8.180 m/s | 0.717 |
| speed_terrain | 19 | 5.3% | 6.895 m/s | 0.767 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 6 |
| insufficient_progress | 5 |
| terrain_coverage_exit | 7 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 54.360 | 42.575 | 0.341 | 0.764 | 2.897 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 62.133 | 53.183 | 0.262 | 0.670 | 3.073 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 60.916 | 49.036 | 0.361 | 0.783 | 3.934 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 60.699 | 45.190 | 0.339 | 0.758 | 3.769 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 61.000 | 47.324 | 0.367 | 0.763 | 3.756 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 60.976 | 50.440 | 0.297 | 0.655 | 3.740 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 60.648 | 46.699 | 0.391 | 0.836 | 4.140 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 59.038 | 43.409 | 0.319 | 0.763 | 3.374 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 60.718 | 50.089 | 0.256 | 0.656 | 3.161 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 60.234 | 46.023 | 0.346 | 0.780 | 3.755 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 56.115 | 44.043 | 0.330 | 0.749 | 2.910 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 54.936 | 43.375 | 0.339 | 0.767 | 2.922 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 58.517 | 46.070 | 0.365 | 0.816 | 3.149 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 85.611 | 66.805 | 0.478 | 0.593 | 0.872 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 67.392 | 49.171 | 0.539 | 0.844 | 2.256 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 57.473 | 44.184 | 0.252 | 0.674 | 2.908 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 58.569 | 49.669 | 0.459 | 0.917 | 3.542 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 57.202 | 44.755 | 0.316 | 0.746 | 2.925 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 62.719 | 50.922 | 0.363 | 0.761 | 3.877 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 63.208 | 41.598 | 0.396 | 0.931 | 3.832 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 57.607 | 40.849 | 0.365 | 0.788 | 3.272 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.429 | 5.24 | 3.107 | 6.956 | 2.429 | 6.96 |
| vx_err_rms | 21 | 3.241 | 3.272 | 2.256 | 3.934 | 0.8719 | 4.14 |
| pitch_abs_max | 21 | 0.2413 | 0.2312 | 0.1797 | 0.3387 | 0.1773 | 0.358 |
| saturated_frac_worst_joint | 21 | 0.4443 | 0.4668 | 0.282 | 0.5571 | 0.02425 | 0.5642 |
| energy_J | 21 | 1.312e+04 | 1.323e+04 | 2882 | 1.901e+04 | 2022 | 2.306e+04 |
| action_score_mean_0_100 | 21 | 60.96 | 60.65 | 54.94 | 67.39 | 54.36 | 85.61 |
| action_score_p10_0_100 | 21 | 47.4 | 46.07 | 41.6 | 53.18 | 40.85 | 66.8 |
| mean_vx_body_mps | 21 | 5.433 | 5.246 | 3.112 | 6.96 | 2.432 | 6.965 |
| max_sustained_forward_2s_mps | 21 | 7.018 | 6.736 | 4.101 | 9.127 | 2.777 | 9.215 |
| cot_abs | 21 | 0.7626 | 0.7635 | 0.655 | 0.917 | 0.5933 | 0.9314 |
| cot_positive | 21 | 0.5594 | 0.5531 | 0.4629 | 0.6878 | 0.4558 | 0.6915 |
| cot_signed | 21 | 0.3562 | 0.3459 | 0.2559 | 0.4784 | 0.2521 | 0.5388 |
| finish_cot_abs | 12 | 0.7627 | 0.7706 | 0.6283 | 0.9187 | 0.5948 | 1.009 |
| finish_cot_signed | 12 | 0.3621 | 0.3403 | 0.2567 | 0.5202 | 0.2559 | 0.5394 |
| finish_100m_s | 10 | 16.38 | 15.67 | 14.68 | 19.74 | 14.66 | 21.02 |
| time_to_80pct_command_s | 21 | 5.244 | 4.616 | 3.577 | 6.777 | 1.056 | 18.96 |
| max_command_overspeed_mps | 21 | 0.299 | 0 | 0 | 1.275 | 0 | 1.467 |
