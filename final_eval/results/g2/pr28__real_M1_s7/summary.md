# Backtest: 20261128T210723Z

- Mode: **nominal**
- Started: 2026-11-28T21:07:23+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 19/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13522; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 61.020/100.
- Grades: GOOD 514, WATCH 6535, POOR 6473.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 47.797 | 0.500 |
| Body stability | 82.852 | 0.250 |
| Action smoothness | 16.535 | 0.100 |
| Actuator headroom | 98.368 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.928 m/s | 0.965 |
| speed_terrain | 19 | 10.5% | 6.409 m/s | 0.996 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 8 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 7 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 61.224 | 52.401 | 0.325 | 1.009 | 3.117 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 63.342 | 54.838 | 0.273 | 0.922 | 3.378 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 58.934 | 47.934 | 0.323 | 1.013 | 3.506 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | False | False | 58.735 | 49.507 | n/a | n/a | 4.672 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 60.000 | 49.028 | 0.340 | 1.113 | 2.495 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 58.328 | 48.756 | 0.291 | 0.903 | 3.482 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 56.928 | 45.933 | 0.333 | 1.060 | 3.061 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 58.386 | 50.359 | 0.354 | 0.936 | 4.467 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 62.077 | 52.240 | 0.312 | 0.866 | 4.565 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 60.190 | 47.499 | 0.344 | 0.992 | 3.686 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 60.854 | 50.975 | 0.344 | 1.113 | 2.826 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 58.690 | 48.833 | 0.330 | 1.030 | 3.213 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 61.132 | 51.846 | 0.329 | 1.056 | 2.894 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 72.508 | 60.228 | 0.562 | 0.763 | 0.791 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 63.644 | 51.695 | 0.568 | 0.920 | 1.922 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 59.275 | 48.554 | 0.269 | 1.036 | 2.278 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 60.513 | 52.148 | 0.421 | 1.210 | 3.886 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 56.097 | 46.654 | 0.315 | 0.967 | 3.263 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 70.461 | 48.562 | 0.325 | 1.023 | 2.931 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 65.982 | 45.960 | 0.340 | 0.932 | 3.815 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | False | False | 57.955 | 47.183 | n/a | n/a | 4.024 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.925 | 5.379 | 2.805 | 6.703 | 2.796 | 6.83 |
| vx_err_rms | 21 | 3.251 | 3.263 | 1.922 | 4.565 | 0.7915 | 4.672 |
| pitch_abs_max | 21 | 0.18 | 0.1682 | 0.1465 | 0.2373 | 0.1373 | 0.2459 |
| saturated_frac_worst_joint | 21 | 0.2166 | 0.1969 | 0.1123 | 0.4289 | 0.099 | 0.4553 |
| energy_J | 21 | 1.616e+04 | 1.333e+04 | 3149 | 2.71e+04 | 2593 | 2.944e+04 |
| action_score_mean_0_100 | 21 | 61.2 | 60.19 | 56.93 | 70.46 | 56.1 | 72.51 |
| action_score_p10_0_100 | 21 | 50.05 | 49.03 | 45.96 | 54.84 | 45.93 | 60.23 |
| mean_vx_body_mps | 21 | 4.929 | 5.384 | 2.806 | 6.708 | 2.801 | 6.835 |
| max_sustained_forward_2s_mps | 21 | 6.458 | 6.497 | 4.102 | 8.185 | 3.336 | 8.405 |
| cot_abs | 19 | 0.9929 | 1.009 | 0.8559 | 1.123 | 0.7628 | 1.21 |
| cot_positive | 19 | 0.6727 | 0.6676 | 0.5964 | 0.7508 | 0.5894 | 0.8156 |
| cot_signed | 19 | 0.3525 | 0.3301 | 0.2724 | 0.5626 | 0.2688 | 0.5675 |
| finish_cot_abs | 10 | 1.024 | 1.04 | 0.8356 | 1.202 | 0.7644 | 1.256 |
| finish_cot_signed | 10 | 0.3806 | 0.3351 | 0.2749 | 0.5666 | 0.271 | 0.5693 |
| finish_100m_s | 8 | 18.24 | 18.44 | 15.57 | 20.9 | 14.75 | 21.76 |
| time_to_80pct_command_s | 15 | 4.303 | 4.017 | 1.257 | 7.96 | 0.588 | 8.562 |
| max_command_overspeed_mps | 21 | 0.04394 | 0 | 0 | 0.1223 | 0 | 0.762 |
