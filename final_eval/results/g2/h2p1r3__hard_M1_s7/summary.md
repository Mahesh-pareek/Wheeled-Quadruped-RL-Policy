# Backtest: 20261129T083755Z

- Mode: **nominal**
- Started: 2026-11-29T08:37:55+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13225; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 57.201/100.
- Grades: GOOD 215, WATCH 4945, POOR 8065.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 41.009 | 0.500 |
| Body stability | 82.396 | 0.250 |
| Action smoothness | 13.502 | 0.100 |
| Actuator headroom | 98.314 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.312 m/s | 0.902 |
| speed_terrain | 19 | 10.5% | 6.196 m/s | 0.910 |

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
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 58.347 | 46.241 | 0.332 | 0.999 | 2.999 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 55.554 | 44.329 | 0.245 | 0.805 | 3.057 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 49.341 | 37.208 | 0.328 | 0.915 | 3.105 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 54.814 | 44.886 | 0.312 | 0.928 | 4.097 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 50.810 | 36.794 | 0.303 | 0.888 | 3.158 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 54.886 | 42.718 | 0.273 | 0.748 | 3.785 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 55.261 | 42.667 | 0.317 | 0.812 | 4.226 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 59.998 | 48.890 | 0.299 | 0.884 | 4.186 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 54.597 | 43.882 | 0.275 | 0.867 | 3.833 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 53.713 | 37.394 | 0.286 | 0.838 | 3.145 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 57.488 | 46.702 | 0.325 | 0.981 | 2.957 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 58.006 | 46.814 | 0.334 | 0.990 | 3.111 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 60.157 | 49.687 | 0.328 | 0.949 | 3.393 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 69.787 | 57.614 | 0.566 | 0.803 | 0.831 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 61.269 | 48.164 | 0.560 | 0.915 | 1.942 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 59.951 | 47.201 | 0.259 | 0.902 | 2.522 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 58.382 | 49.649 | 0.415 | 1.089 | 3.620 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 52.641 | 44.623 | 0.314 | 0.971 | 2.939 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 53.516 | 39.313 | 0.298 | 0.830 | 3.319 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 65.240 | 44.080 | 0.316 | 0.951 | 3.626 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 55.046 | 43.053 | 0.354 | 1.028 | 3.315 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.079 | 5.393 | 2.96 | 5.961 | 2.805 | 6.293 |
| vx_err_rms | 21 | 3.198 | 3.158 | 1.942 | 4.186 | 0.8314 | 4.226 |
| pitch_abs_max | 21 | 0.2619 | 0.2642 | 0.189 | 0.3203 | 0.1726 | 0.3302 |
| saturated_frac_worst_joint | 21 | 0.2313 | 0.2141 | 0.1684 | 0.4274 | 0.1377 | 0.4632 |
| energy_J | 21 | 1.46e+04 | 1.083e+04 | 3130 | 2.383e+04 | 2738 | 2.629e+04 |
| action_score_mean_0_100 | 21 | 57.09 | 55.55 | 50.81 | 65.24 | 49.34 | 69.79 |
| action_score_p10_0_100 | 21 | 44.85 | 44.62 | 37.21 | 49.69 | 36.79 | 57.61 |
| mean_vx_body_mps | 21 | 5.085 | 5.4 | 2.96 | 5.971 | 2.81 | 6.299 |
| max_sustained_forward_2s_mps | 21 | 6.207 | 6.275 | 4.065 | 7.301 | 3.43 | 7.336 |
| cot_abs | 21 | 0.9093 | 0.9149 | 0.8032 | 1.028 | 0.7482 | 1.089 |
| cot_positive | 21 | 0.6222 | 0.6216 | 0.5251 | 0.7377 | 0.5108 | 0.7522 |
| cot_signed | 21 | 0.3352 | 0.3162 | 0.2585 | 0.5599 | 0.2448 | 0.5664 |
| finish_cot_abs | 10 | 0.9564 | 0.9833 | 0.8092 | 1.076 | 0.8071 | 1.124 |
| finish_cot_signed | 10 | 0.3733 | 0.3364 | 0.2531 | 0.5652 | 0.2467 | 0.5691 |
| finish_100m_s | 8 | 18.16 | 17.85 | 16.57 | 20.16 | 16.03 | 20.58 |
| time_to_80pct_command_s | 9 | 3.457 | 3.016 | 1.071 | 6.822 | 0.6 | 8.179 |
| max_command_overspeed_mps | 21 | 0.03904 | 0 | 0 | 0 | 0 | 0.8198 |
