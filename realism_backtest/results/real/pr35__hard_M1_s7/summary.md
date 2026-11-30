# Backtest: 20261130T185634Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:34+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 15/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12896; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 55.395/100.
- Grades: GOOD 10, WATCH 4578, POOR 8308.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 37.995 | 0.500 |
| Body stability | 81.882 | 0.250 |
| Action smoothness | 17.047 | 0.100 |
| Actuator headroom | 94.814 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.750 m/s | 0.912 |
| speed_terrain | 19 | 0.0% | 5.986 m/s | 1.003 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 10 |
| insufficient_progress | 11 |
| safety:self_collision | 6 |
| terrain_coverage_exit | 6 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 6 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 55.772 | 45.860 | 0.360 | 1.009 | 3.561 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 57.036 | 43.785 | 0.290 | 0.815 | 3.580 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | False | False | 52.461 | 39.958 | n/a | n/a | 3.700 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | False | False | 54.063 | 37.957 | n/a | n/a | 5.857 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 53.432 | 38.921 | 0.375 | 1.020 | 3.632 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 51.706 | 40.683 | 0.327 | 0.894 | 3.696 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 52.661 | 38.963 | 0.403 | 1.120 | 3.666 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | False | False | 54.707 | 39.065 | n/a | n/a | 5.086 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 60.016 | 45.591 | 0.307 | 0.795 | 4.893 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | False | False | 58.920 | 45.754 | n/a | n/a | 4.452 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | False | False | 57.991 | 45.813 | n/a | n/a | 3.954 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 56.336 | 44.924 | 0.365 | 1.021 | 3.664 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 57.011 | 46.041 | 0.361 | 0.993 | 3.623 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | False | False | 71.331 | 63.254 | n/a | n/a | 1.138 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 62.670 | 53.960 | 0.341 | 0.965 | 1.982 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 51.208 | 40.765 | 0.274 | 0.884 | 3.117 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 58.535 | 47.217 | 0.481 | 1.163 | 4.407 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 51.611 | 39.080 | 0.335 | 0.951 | 3.658 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 50.550 | 36.925 | 0.393 | 1.086 | 3.915 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 53.741 | 37.980 | 0.400 | 1.087 | 4.752 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 55.445 | 40.890 | 0.388 | 1.057 | 3.758 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.533 | 4.986 | 2.833 | 5.318 | 2.378 | 5.66 |
| vx_err_rms | 21 | 3.814 | 3.696 | 1.982 | 5.086 | 1.138 | 5.857 |
| pitch_abs_max | 21 | 0.313 | 0.342 | 0.184 | 0.4105 | 0.1011 | 0.5131 |
| saturated_frac_worst_joint | 21 | 0.4614 | 0.4921 | 0.1909 | 0.6306 | 0.0404 | 0.6353 |
| energy_J | 21 | 1.366e+04 | 1.134e+04 | 3281 | 2.459e+04 | 939.8 | 2.806e+04 |
| action_score_mean_0_100 | 21 | 56.06 | 55.45 | 51.21 | 62.67 | 50.55 | 71.33 |
| action_score_p10_0_100 | 21 | 43.49 | 40.89 | 37.96 | 53.96 | 36.92 | 63.25 |
| mean_vx_body_mps | 21 | 4.538 | 4.991 | 2.841 | 5.325 | 2.388 | 5.664 |
| max_sustained_forward_2s_mps | 21 | 6.059 | 6.548 | 3.842 | 7.645 | 2.775 | 7.719 |
| cot_abs | 15 | 0.9906 | 1.009 | 0.8092 | 1.133 | 0.7955 | 1.163 |
| cot_positive | 15 | 0.6753 | 0.6846 | 0.552 | 0.7794 | 0.5514 | 0.8218 |
| cot_signed | 15 | 0.36 | 0.361 | 0.2848 | 0.4261 | 0.2738 | 0.4806 |
| finish_cot_abs | 8 | 1.011 | 1.021 | 0.8552 | 1.168 | 0.8355 | 1.222 |
| finish_cot_signed | 8 | 0.364 | 0.3655 | 0.2835 | 0.4617 | 0.2764 | 0.5049 |
| finish_100m_s | 7 | 20.85 | 20.74 | 18.41 | 23.84 | 17.82 | 24.84 |
| time_to_80pct_command_s | 16 | 4.459 | 3.225 | 1.465 | 11.18 | 0.8525 | 24.19 |
| max_command_overspeed_mps | 21 | 0.02962 | 0 | 0 | 0.2711 | 0 | 0.2969 |
