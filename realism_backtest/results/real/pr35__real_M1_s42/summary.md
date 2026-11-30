# Backtest: 20261130T185659Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:59+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 11853; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 51.276/100.
- Grades: GOOD 44, WATCH 3014, POOR 8795.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 32.963 | 0.500 |
| Body stability | 80.411 | 0.250 |
| Action smoothness | 10.836 | 0.100 |
| Actuator headroom | 90.720 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 8.935 m/s | 0.992 |
| speed_terrain | 19 | 0.0% | 7.525 m/s | 1.028 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 7 |
| terrain_coverage_exit | 10 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 49.221 | 37.116 | 0.357 | 1.091 | 2.463 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 47.438 | 36.536 | 0.287 | 0.894 | 2.687 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 50.189 | 36.193 | 0.399 | 1.130 | 3.255 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 59.093 | 44.122 | 0.376 | 0.967 | 4.275 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 55.337 | 39.698 | 0.391 | 1.038 | 3.773 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 46.309 | 34.887 | 0.338 | 0.946 | 3.060 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 51.269 | 35.054 | 0.391 | 1.114 | 3.372 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 58.685 | 46.319 | 0.352 | 0.910 | 4.132 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 47.556 | 35.701 | 0.290 | 0.904 | 3.182 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 48.333 | 35.636 | 0.380 | 1.108 | 3.022 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 51.928 | 38.291 | 0.356 | 1.065 | 2.698 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 48.849 | 37.220 | 0.358 | 1.091 | 2.478 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 48.155 | 36.472 | 0.358 | 1.097 | 2.455 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | False | 72.679 | 63.792 | 0.306 | 0.701 | 0.772 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 61.248 | 51.160 | 0.345 | 0.925 | 1.952 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 46.295 | 32.980 | 0.277 | 0.980 | 2.691 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 49.950 | 39.118 | 0.458 | 1.243 | 2.800 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 47.088 | 35.392 | 0.329 | 1.031 | 3.050 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 47.616 | 35.256 | 0.374 | 1.097 | 2.878 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 54.908 | 38.209 | 0.421 | 1.104 | 4.562 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 51.620 | 37.354 | 0.367 | 1.089 | 3.077 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 6.008 | 6.287 | 3.485 | 7.468 | 2.698 | 8.466 |
| vx_err_rms | 21 | 2.983 | 3.022 | 1.952 | 4.275 | 0.7721 | 4.562 |
| pitch_abs_max | 21 | 0.2448 | 0.2317 | 0.1851 | 0.3467 | 0.1741 | 0.3573 |
| saturated_frac_worst_joint | 21 | 0.5403 | 0.575 | 0.2077 | 0.6338 | 0.06571 | 0.6381 |
| energy_J | 21 | 1.725e+04 | 1.544e+04 | 3192 | 2.577e+04 | 2407 | 2.955e+04 |
| action_score_mean_0_100 | 21 | 52.08 | 49.95 | 46.31 | 61.25 | 46.29 | 72.68 |
| action_score_p10_0_100 | 21 | 39.36 | 37.12 | 34.89 | 51.16 | 32.98 | 63.79 |
| mean_vx_body_mps | 21 | 6.015 | 6.293 | 3.491 | 7.475 | 2.703 | 8.473 |
| max_sustained_forward_2s_mps | 21 | 7.659 | 8.493 | 4.266 | 9.092 | 3.083 | 10.3 |
| cot_abs | 21 | 1.025 | 1.065 | 0.894 | 1.13 | 0.7006 | 1.243 |
| cot_positive | 21 | 0.6913 | 0.7145 | 0.5907 | 0.7648 | 0.5033 | 0.8503 |
| cot_signed | 21 | 0.3577 | 0.3581 | 0.2875 | 0.4207 | 0.2767 | 0.4579 |
| finish_cot_abs | 10 | 1.027 | 1.078 | 0.7909 | 1.213 | 0.701 | 1.289 |
| finish_cot_signed | 10 | 0.3484 | 0.3512 | 0.2838 | 0.4258 | 0.279 | 0.475 |
| finish_100m_s | 8 | 14.32 | 13.79 | 12.44 | 16.53 | 11.9 | 16.65 |
| time_to_80pct_command_s | 18 | 2.963 | 3.02 | 1.458 | 4.865 | 0.8205 | 5.231 |
| max_command_overspeed_mps | 21 | 0.4549 | 0.3823 | 0 | 0.9388 | 0 | 2.117 |
