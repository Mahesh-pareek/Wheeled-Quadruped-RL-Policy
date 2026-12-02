# Backtest: 20261130T185659Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:59+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 20/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13561; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 57.129/100.
- Grades: GOOD 242, WATCH 5033, POOR 8286.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 41.022 | 0.500 |
| Body stability | 82.177 | 0.250 |
| Action smoothness | 13.288 | 0.100 |
| Actuator headroom | 98.299 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.333 m/s | 0.883 |
| speed_terrain | 19 | 10.5% | 6.262 m/s | 0.919 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 7 |
| safety:self_collision | 1 |
| terrain_coverage_exit | 8 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 59.056 | 47.730 | 0.332 | 0.993 | 2.995 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 56.656 | 45.290 | 0.242 | 0.773 | 3.395 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 54.387 | 39.568 | 0.325 | 0.861 | 3.652 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 55.395 | 43.318 | 0.324 | 1.026 | 3.833 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | False | False | 52.889 | 40.497 | n/a | n/a | 3.496 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 49.746 | 39.073 | 0.278 | 0.780 | 3.128 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 51.442 | 37.766 | 0.331 | 0.904 | 3.349 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 56.384 | 44.397 | 0.292 | 0.917 | 3.597 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 57.329 | 46.615 | 0.261 | 0.787 | 4.077 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 53.118 | 37.793 | 0.302 | 0.847 | 3.317 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 58.660 | 47.340 | 0.325 | 0.984 | 2.985 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 58.400 | 47.152 | 0.338 | 0.980 | 3.350 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 60.200 | 49.686 | 0.335 | 0.971 | 3.275 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 70.190 | 58.340 | 0.572 | 0.792 | 0.825 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 61.710 | 49.743 | 0.569 | 0.928 | 1.946 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 57.114 | 46.142 | 0.261 | 0.913 | 2.520 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 56.851 | 47.497 | 0.415 | 1.104 | 3.649 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 51.378 | 43.392 | 0.315 | 0.977 | 2.878 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 55.941 | 40.321 | 0.299 | 0.817 | 3.683 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 66.001 | 45.016 | 0.305 | 0.938 | 3.387 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 55.278 | 41.883 | 0.357 | 1.027 | 3.288 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.103 | 5.36 | 3.128 | 5.871 | 2.769 | 6.282 |
| vx_err_rms | 21 | 3.173 | 3.349 | 1.946 | 3.833 | 0.8245 | 4.077 |
| pitch_abs_max | 21 | 0.258 | 0.2417 | 0.1962 | 0.3401 | 0.1917 | 0.3548 |
| saturated_frac_worst_joint | 21 | 0.2292 | 0.2148 | 0.1781 | 0.4208 | 0.1373 | 0.453 |
| energy_J | 21 | 1.507e+04 | 1.306e+04 | 3168 | 2.386e+04 | 2698 | 2.735e+04 |
| action_score_mean_0_100 | 21 | 57.05 | 56.66 | 51.38 | 66 | 49.75 | 70.19 |
| action_score_p10_0_100 | 21 | 44.69 | 45.02 | 37.79 | 49.74 | 37.77 | 58.34 |
| mean_vx_body_mps | 21 | 5.109 | 5.364 | 3.128 | 5.879 | 2.774 | 6.288 |
| max_sustained_forward_2s_mps | 21 | 6.269 | 6.464 | 4.1 | 7.094 | 3.366 | 7.169 |
| cot_abs | 20 | 0.9159 | 0.9223 | 0.7795 | 1.031 | 0.7735 | 1.104 |
| cot_positive | 20 | 0.6275 | 0.6337 | 0.5232 | 0.749 | 0.5075 | 0.7593 |
| cot_signed | 20 | 0.3391 | 0.3249 | 0.26 | 0.5695 | 0.2416 | 0.5722 |
| finish_cot_abs | 10 | 0.9626 | 0.9957 | 0.7912 | 1.102 | 0.7887 | 1.169 |
| finish_cot_signed | 10 | 0.3779 | 0.3386 | 0.2546 | 0.5722 | 0.2464 | 0.5742 |
| finish_100m_s | 8 | 18.5 | 18.44 | 16.67 | 20.58 | 16.11 | 21.3 |
| time_to_80pct_command_s | 12 | 3.933 | 3.334 | 1.246 | 7.181 | 0.5965 | 7.469 |
| max_command_overspeed_mps | 21 | 0.03945 | 0 | 0 | 0 | 0 | 0.8285 |
