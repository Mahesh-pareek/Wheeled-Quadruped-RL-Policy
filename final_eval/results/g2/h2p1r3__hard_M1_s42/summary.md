# Backtest: 20261129T083441Z

- Mode: **nominal**
- Started: 2026-11-29T08:34:41+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14175; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 57.372/100.
- Grades: GOOD 445, WATCH 5013, POOR 8717.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 41.009 | 0.500 |
| Body stability | 82.595 | 0.250 |
| Action smoothness | 14.718 | 0.100 |
| Actuator headroom | 98.312 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.292 m/s | 0.881 |
| speed_terrain | 19 | 5.3% | 6.298 m/s | 0.913 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 7 |
| terrain_coverage_exit | 8 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 58.437 | 48.082 | 0.331 | 0.982 | 3.039 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 57.409 | 45.919 | 0.250 | 0.780 | 3.465 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 54.320 | 40.084 | 0.323 | 0.859 | 3.578 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 56.728 | 46.901 | 0.296 | 0.907 | 3.875 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 52.979 | 39.874 | 0.307 | 0.838 | 3.404 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 50.087 | 38.829 | 0.246 | 0.741 | 3.063 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 52.050 | 38.467 | 0.318 | 0.883 | 3.317 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 55.337 | 44.434 | 0.291 | 0.925 | 3.846 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 55.471 | 43.559 | 0.251 | 0.808 | 3.692 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 54.223 | 41.020 | 0.308 | 0.788 | 3.744 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 59.632 | 47.938 | 0.327 | 0.982 | 2.964 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 58.695 | 46.528 | 0.331 | 0.997 | 3.003 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 59.374 | 47.369 | 0.340 | 0.982 | 3.427 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 70.074 | 58.082 | 0.572 | 0.793 | 0.824 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 61.553 | 48.951 | 0.562 | 0.922 | 1.950 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 57.463 | 45.343 | 0.263 | 0.921 | 2.542 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 57.491 | 48.037 | 0.412 | 1.088 | 3.654 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 50.849 | 42.672 | 0.309 | 0.971 | 2.877 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 66.977 | 42.897 | 0.291 | 0.865 | 2.870 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 61.623 | 41.658 | 0.321 | 1.060 | 3.437 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 55.874 | 42.663 | 0.358 | 1.023 | 3.281 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.037 | 5.264 | 3.366 | 5.875 | 2.783 | 6.245 |
| vx_err_rms | 21 | 3.136 | 3.317 | 1.95 | 3.846 | 0.8241 | 3.875 |
| pitch_abs_max | 21 | 0.2658 | 0.2577 | 0.1846 | 0.3718 | 0.1681 | 0.4332 |
| saturated_frac_worst_joint | 21 | 0.2239 | 0.21 | 0.1293 | 0.4355 | 0.119 | 0.4625 |
| energy_J | 21 | 1.544e+04 | 1.342e+04 | 3158 | 2.401e+04 | 2702 | 2.683e+04 |
| action_score_mean_0_100 | 21 | 57.46 | 57.41 | 50.85 | 66.98 | 50.09 | 70.07 |
| action_score_p10_0_100 | 21 | 44.73 | 44.43 | 38.83 | 48.95 | 38.47 | 58.08 |
| mean_vx_body_mps | 21 | 5.042 | 5.268 | 3.375 | 5.882 | 2.788 | 6.251 |
| max_sustained_forward_2s_mps | 21 | 6.297 | 6.533 | 4.047 | 7.133 | 3.385 | 7.182 |
| cot_abs | 21 | 0.9103 | 0.921 | 0.7797 | 1.06 | 0.7414 | 1.088 |
| cot_positive | 21 | 0.622 | 0.6078 | 0.515 | 0.7424 | 0.4937 | 0.75 |
| cot_signed | 21 | 0.3337 | 0.318 | 0.2503 | 0.5624 | 0.246 | 0.5723 |
| finish_cot_abs | 10 | 0.9654 | 0.9971 | 0.7963 | 1.094 | 0.7956 | 1.148 |
| finish_cot_signed | 10 | 0.378 | 0.3353 | 0.2607 | 0.5694 | 0.2559 | 0.5744 |
| finish_100m_s | 8 | 18.51 | 17.94 | 16.76 | 20.72 | 16.21 | 21.18 |
| time_to_80pct_command_s | 13 | 4.438 | 3.68 | 1.307 | 7.37 | 0.5965 | 7.651 |
| max_command_overspeed_mps | 21 | 0.03975 | 0 | 0 | 0 | 0 | 0.8347 |
