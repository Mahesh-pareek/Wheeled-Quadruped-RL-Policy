# Backtest: 20261128T205958Z

- Mode: **nominal**
- Started: 2026-11-28T20:59:58+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14659; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.507/100.
- Grades: GOOD 211, WATCH 7258, POOR 7190.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 44.610 | 0.500 |
| Body stability | 86.556 | 0.250 |
| Action smoothness | 17.460 | 0.100 |
| Actuator headroom | 98.780 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.408 m/s | 0.809 |
| speed_terrain | 19 | 5.3% | 5.661 m/s | 0.871 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 8 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 63.239 | 55.908 | 0.336 | 0.959 | 3.576 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 58.367 | 53.436 | 0.236 | 0.660 | 3.625 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 57.004 | 46.682 | 0.299 | 0.806 | 3.437 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 60.843 | 52.985 | 0.301 | 0.913 | 4.220 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 57.868 | 48.528 | 0.298 | 0.791 | 3.531 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 58.615 | 49.579 | 0.236 | 0.673 | 3.541 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 56.567 | 45.869 | 0.301 | 0.818 | 3.401 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 60.460 | 51.314 | 0.295 | 0.916 | 4.070 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 61.203 | 55.347 | 0.270 | 0.752 | 4.430 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 56.558 | 46.150 | 0.292 | 0.790 | 3.467 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 63.206 | 55.728 | 0.328 | 0.949 | 3.596 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 63.581 | 56.502 | 0.337 | 0.967 | 3.625 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 63.186 | 55.756 | 0.337 | 0.967 | 3.588 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 70.074 | 58.082 | 0.572 | 0.793 | 0.824 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 61.553 | 48.951 | 0.562 | 0.922 | 1.950 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 58.966 | 49.753 | 0.241 | 0.788 | 3.138 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 59.593 | 53.766 | 0.437 | 1.038 | 4.334 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 55.638 | 49.500 | 0.306 | 0.916 | 3.394 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 58.501 | 48.571 | 0.298 | 0.804 | 3.403 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 64.497 | 45.158 | 0.316 | 0.987 | 3.749 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 60.540 | 51.869 | 0.356 | 0.962 | 3.917 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.728 | 4.995 | 3.054 | 5.422 | 2.783 | 5.51 |
| vx_err_rms | 21 | 3.467 | 3.576 | 1.95 | 4.334 | 0.8241 | 4.43 |
| pitch_abs_max | 21 | 0.1734 | 0.1741 | 0.124 | 0.2248 | 0.07863 | 0.3187 |
| saturated_frac_worst_joint | 21 | 0.2403 | 0.2396 | 0.1662 | 0.4355 | 0.1073 | 0.4625 |
| energy_J | 21 | 1.391e+04 | 1.075e+04 | 3158 | 2.398e+04 | 2702 | 2.595e+04 |
| action_score_mean_0_100 | 21 | 60.48 | 60.46 | 56.56 | 64.5 | 55.64 | 70.07 |
| action_score_p10_0_100 | 21 | 51.4 | 51.31 | 45.87 | 56.5 | 45.16 | 58.08 |
| mean_vx_body_mps | 21 | 4.732 | 4.999 | 3.054 | 5.428 | 2.788 | 5.514 |
| max_sustained_forward_2s_mps | 21 | 5.637 | 5.63 | 4.047 | 6.751 | 3.385 | 6.755 |
| cot_abs | 21 | 0.8652 | 0.9128 | 0.6726 | 0.9871 | 0.6604 | 1.038 |
| cot_positive | 21 | 0.5982 | 0.6068 | 0.4545 | 0.7376 | 0.4481 | 0.7424 |
| cot_signed | 21 | 0.3311 | 0.3011 | 0.2363 | 0.5624 | 0.2359 | 0.5723 |
| finish_cot_abs | 10 | 0.9281 | 0.9758 | 0.7281 | 1.083 | 0.6729 | 1.122 |
| finish_cot_signed | 10 | 0.3809 | 0.3434 | 0.2429 | 0.5694 | 0.2404 | 0.5744 |
| finish_100m_s | 8 | 21.02 | 20.58 | 19.14 | 24.21 | 18.52 | 25.71 |
| time_to_80pct_command_s | 6 | 4.895 | 6.275 | 0.8924 | 7.445 | 0.5965 | 7.667 |
| max_command_overspeed_mps | 21 | 0.03975 | 0 | 0 | 0 | 0 | 0.8347 |
