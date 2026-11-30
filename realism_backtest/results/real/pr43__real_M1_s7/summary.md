# Backtest: 20261130T185634Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:34+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 19; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 19/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13947; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 57.020/100.
- Grades: GOOD 279, WATCH 5130, POOR 8538.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 39.631 | 0.500 |
| Body stability | 82.203 | 0.250 |
| Action smoothness | 22.396 | 0.100 |
| Actuator headroom | 96.096 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.757 m/s | 0.782 |
| speed_terrain | 19 | 5.3% | 5.775 m/s | 0.882 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 7 |
| insufficient_progress | 7 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 6 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 57.092 | 45.376 | 0.416 | 0.860 | 3.726 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 58.169 | 46.280 | 0.304 | 0.704 | 3.515 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | False | False | 51.178 | 42.764 | n/a | n/a | 6.368 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 57.524 | 47.866 | 0.413 | 0.939 | 4.439 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | False | False | 53.591 | 39.334 | n/a | n/a | 3.376 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 57.886 | 47.031 | 0.298 | 0.688 | 3.403 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 58.236 | 47.454 | 0.403 | 0.907 | 4.172 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 57.454 | 47.330 | 0.409 | 0.925 | 4.477 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 58.604 | 50.620 | 0.349 | 0.788 | 4.662 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 56.022 | 43.780 | 0.385 | 0.872 | 3.417 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 56.559 | 45.064 | 0.410 | 0.850 | 3.727 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 54.320 | 42.699 | 0.395 | 0.986 | 3.444 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 56.242 | 45.217 | 0.388 | 0.907 | 3.347 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 66.259 | 56.357 | 0.587 | 0.778 | 0.786 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 64.665 | 51.119 | 0.591 | 0.948 | 2.123 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 50.294 | 38.222 | 0.305 | 0.895 | 2.720 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 55.376 | 45.319 | 0.459 | 0.946 | 3.453 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 54.084 | 44.054 | 0.393 | 0.836 | 3.589 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 68.744 | 45.721 | 0.367 | 0.921 | 3.350 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 56.954 | 43.200 | 0.398 | 0.942 | 4.411 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 55.766 | 44.913 | 0.396 | 0.866 | 3.393 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.576 | 4.868 | 2.658 | 5.565 | 2.228 | 5.986 |
| vx_err_rms | 21 | 3.614 | 3.453 | 2.123 | 4.662 | 0.7858 | 6.368 |
| pitch_abs_max | 21 | 0.2664 | 0.2389 | 0.1828 | 0.3514 | 0.1716 | 0.6233 |
| saturated_frac_worst_joint | 21 | 0.8394 | 0.8681 | 0.6071 | 0.9623 | 0.4607 | 0.9643 |
| energy_J | 21 | 1.323e+04 | 1.193e+04 | 2613 | 2.274e+04 | 1224 | 2.403e+04 |
| action_score_mean_0_100 | 21 | 57.38 | 56.95 | 51.18 | 66.26 | 50.29 | 68.74 |
| action_score_p10_0_100 | 21 | 45.7 | 45.32 | 39.33 | 51.12 | 38.22 | 56.36 |
| mean_vx_body_mps | 21 | 4.581 | 4.87 | 2.664 | 5.574 | 2.26 | 5.99 |
| max_sustained_forward_2s_mps | 21 | 5.774 | 6.119 | 3.13 | 7.145 | 0 | 7.338 |
| cot_abs | 19 | 0.8715 | 0.895 | 0.7023 | 0.952 | 0.6882 | 0.9863 |
| cot_positive | 19 | 0.6375 | 0.6442 | 0.5027 | 0.709 | 0.4932 | 0.7698 |
| cot_signed | 19 | 0.4035 | 0.3956 | 0.3031 | 0.5875 | 0.2982 | 0.5914 |
| finish_cot_abs | 11 | 0.8696 | 0.8832 | 0.6984 | 1.021 | 0.6887 | 1.052 |
| finish_cot_signed | 11 | 0.4203 | 0.397 | 0.3019 | 0.5869 | 0.2984 | 0.5901 |
| finish_100m_s | 9 | 19.62 | 19.53 | 17.72 | 21.09 | 16.86 | 21.1 |
| time_to_80pct_command_s | 15 | 4.435 | 3.594 | 1.549 | 7.971 | 0.5425 | 8.917 |
| max_command_overspeed_mps | 21 | 0.03541 | 0 | 0 | 0.3614 | 0 | 0.3822 |
