# Backtest: 20261130T185639Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14377; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.658/100.
- Grades: GOOD 195, WATCH 7317, POOR 6865.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 44.962 | 0.500 |
| Body stability | 86.427 | 0.250 |
| Action smoothness | 17.535 | 0.100 |
| Actuator headroom | 98.778 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.427 m/s | 0.811 |
| speed_terrain | 19 | 5.3% | 5.636 m/s | 0.874 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 9 |
| terrain_coverage_exit | 9 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 63.218 | 55.770 | 0.335 | 0.967 | 3.594 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 58.925 | 54.100 | 0.236 | 0.655 | 3.626 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 56.074 | 46.209 | 0.299 | 0.784 | 3.577 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 59.114 | 51.660 | 0.309 | 0.922 | 4.322 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 58.820 | 48.840 | 0.283 | 0.782 | 3.275 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 58.859 | 49.940 | 0.246 | 0.683 | 3.695 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 57.027 | 47.433 | 0.306 | 0.812 | 3.498 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 58.437 | 51.914 | 0.309 | 0.922 | 4.352 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 61.638 | 55.585 | 0.275 | 0.768 | 4.462 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 57.070 | 47.721 | 0.296 | 0.797 | 3.453 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 63.586 | 56.142 | 0.327 | 0.947 | 3.567 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 63.509 | 56.286 | 0.337 | 0.967 | 3.586 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 63.091 | 56.100 | 0.340 | 0.974 | 3.632 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 69.860 | 58.075 | 0.566 | 0.802 | 0.830 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | False | 61.492 | 48.532 | 0.563 | 0.932 | 1.949 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 61.789 | 52.587 | 0.238 | 0.773 | 3.080 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 59.795 | 54.077 | 0.442 | 1.061 | 4.357 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 55.530 | 48.707 | 0.312 | 0.934 | 3.475 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 58.441 | 48.273 | 0.307 | 0.815 | 3.557 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 64.153 | 46.473 | 0.315 | 0.970 | 3.739 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 60.565 | 52.566 | 0.357 | 0.956 | 3.944 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.691 | 4.996 | 3.03 | 5.56 | 2.803 | 5.57 |
| vx_err_rms | 21 | 3.503 | 3.586 | 1.949 | 4.357 | 0.8299 | 4.462 |
| pitch_abs_max | 21 | 0.1733 | 0.1742 | 0.1262 | 0.2298 | 0.07458 | 0.3131 |
| saturated_frac_worst_joint | 21 | 0.2375 | 0.2216 | 0.1635 | 0.4132 | 0.09833 | 0.459 |
| energy_J | 21 | 1.361e+04 | 9601 | 3178 | 2.332e+04 | 2737 | 2.592e+04 |
| action_score_mean_0_100 | 21 | 60.52 | 59.79 | 56.07 | 64.15 | 55.53 | 69.86 |
| action_score_p10_0_100 | 21 | 51.76 | 51.91 | 46.47 | 56.29 | 46.21 | 58.08 |
| mean_vx_body_mps | 21 | 4.696 | 4.999 | 3.031 | 5.566 | 2.808 | 5.574 |
| max_sustained_forward_2s_mps | 21 | 5.616 | 5.647 | 4.164 | 6.719 | 3.424 | 6.768 |
| cot_abs | 21 | 0.8678 | 0.9219 | 0.6833 | 0.9737 | 0.6552 | 1.061 |
| cot_positive | 21 | 0.6005 | 0.6155 | 0.4649 | 0.7474 | 0.4454 | 0.7514 |
| cot_signed | 21 | 0.3333 | 0.309 | 0.2377 | 0.5632 | 0.2356 | 0.5662 |
| finish_cot_abs | 10 | 0.9287 | 0.9812 | 0.7201 | 1.07 | 0.6694 | 1.121 |
| finish_cot_signed | 10 | 0.3796 | 0.3496 | 0.2406 | 0.5657 | 0.2406 | 0.5687 |
| finish_100m_s | 8 | 20.92 | 20.69 | 18.94 | 23.73 | 18.16 | 25.29 |
| time_to_80pct_command_s | 6 | 4.736 | 6.242 | 0.8937 | 6.802 | 0.6 | 6.825 |
| max_command_overspeed_mps | 21 | 0.03904 | 0 | 0 | 0.006294 | 0 | 0.8134 |
