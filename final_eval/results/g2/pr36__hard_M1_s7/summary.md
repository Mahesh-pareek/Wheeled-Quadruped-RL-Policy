# Backtest: 20261128T211457Z

- Mode: **nominal**
- Started: 2026-11-28T21:14:57+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 18/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12732; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.943/100.
- Grades: GOOD 152, WATCH 4716, POOR 7864.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 42.044 | 0.500 |
| Body stability | 79.887 | 0.250 |
| Action smoothness | 18.409 | 0.100 |
| Actuator headroom | 94.054 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.528 m/s | 0.835 |
| speed_terrain | 19 | 0.0% | 5.561 m/s | 0.929 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 10 |
| insufficient_progress | 8 |
| safety:self_collision | 3 |
| terrain_coverage_exit | 8 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 3 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 60.636 | 52.996 | 0.375 | 0.924 | 2.801 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 59.164 | 50.740 | 0.302 | 0.746 | 2.977 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 54.934 | 44.552 | 0.372 | 0.907 | 3.326 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 50.896 | 40.446 | 0.359 | 0.908 | 3.163 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 55.992 | 46.971 | 0.368 | 0.903 | 3.382 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 58.916 | 46.888 | 0.290 | 0.754 | 3.033 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 50.611 | 41.614 | 0.411 | 0.976 | 3.708 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 43.202 | 34.850 | 0.524 | 1.158 | 4.665 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 54.305 | 43.932 | 0.311 | 0.779 | 3.317 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 51.655 | 42.804 | 0.384 | 0.918 | 3.475 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 60.119 | 52.209 | 0.366 | 0.905 | 2.774 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 60.181 | 52.311 | 0.378 | 0.923 | 2.842 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 60.393 | 52.501 | 0.379 | 0.930 | 2.834 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | False | False | 71.237 | 63.108 | n/a | n/a | 1.043 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | False | False | 63.820 | 56.304 | n/a | n/a | 2.435 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 58.746 | 48.535 | 0.283 | 0.823 | 2.300 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 60.417 | 53.435 | 0.497 | 1.045 | 3.498 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | False | False | 51.781 | 41.793 | n/a | n/a | 6.245 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 54.688 | 44.687 | 0.379 | 0.904 | 3.375 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 58.760 | 42.665 | 0.434 | 1.087 | 3.505 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 57.987 | 44.941 | 0.399 | 0.943 | 3.093 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.106 | 5.58 | 2.665 | 6.01 | 2.343 | 6.682 |
| vx_err_rms | 21 | 3.228 | 3.163 | 2.3 | 4.665 | 1.043 | 6.245 |
| pitch_abs_max | 21 | 0.1791 | 0.1773 | 0.1156 | 0.2719 | 0.1001 | 0.3061 |
| saturated_frac_worst_joint | 21 | 0.9652 | 0.9992 | 0.6864 | 0.9994 | 0.6107 | 0.9995 |
| energy_J | 21 | 1.442e+04 | 1.475e+04 | 1370 | 2.186e+04 | 1287 | 2.447e+04 |
| action_score_mean_0_100 | 21 | 57.07 | 58.75 | 50.61 | 63.82 | 43.2 | 71.24 |
| action_score_p10_0_100 | 21 | 47.54 | 46.89 | 40.45 | 56.3 | 34.85 | 63.11 |
| mean_vx_body_mps | 21 | 5.114 | 5.588 | 2.68 | 6.017 | 2.355 | 6.689 |
| max_sustained_forward_2s_mps | 21 | 5.653 | 6.466 | 0 | 6.724 | 0 | 7.288 |
| cot_abs | 18 | 0.9185 | 0.9132 | 0.7526 | 1.098 | 0.7462 | 1.158 |
| cot_positive | 18 | 0.6485 | 0.6456 | 0.524 | 0.7814 | 0.522 | 0.8409 |
| cot_signed | 18 | 0.3784 | 0.3764 | 0.2891 | 0.5013 | 0.2826 | 0.5239 |
| finish_cot_abs | 8 | 0.9075 | 0.9211 | 0.7744 | 1.018 | 0.7456 | 1.059 |
| finish_cot_signed | 8 | 0.3703 | 0.3748 | 0.2907 | 0.4619 | 0.2845 | 0.504 |
| finish_100m_s | 8 | 17.12 | 17.01 | 15.64 | 18.89 | 15.05 | 19.68 |
| time_to_80pct_command_s | 10 | 5.503 | 6.438 | 0.9429 | 8.681 | 0.661 | 9.438 |
| max_command_overspeed_mps | 21 | 0.04083 | 0 | 0 | 0.1548 | 0 | 0.7026 |
