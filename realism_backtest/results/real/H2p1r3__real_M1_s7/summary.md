# Backtest: 20261130T185639Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12470; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 51.295/100.
- Grades: GOOD 84, WATCH 2776, POOR 9610.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 30.869 | 0.500 |
| Body stability | 79.752 | 0.250 |
| Action smoothness | 11.392 | 0.100 |
| Actuator headroom | 98.557 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.983 m/s | 0.891 |
| speed_terrain | 19 | 10.5% | 6.938 m/s | 0.932 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 5 |
| terrain_coverage_exit | 10 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 55.227 | 41.978 | 0.323 | 0.995 | 2.990 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 50.411 | 38.672 | 0.237 | 0.786 | 3.034 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 45.836 | 35.071 | 0.317 | 0.928 | 2.557 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 52.831 | 38.331 | 0.299 | 0.890 | 3.596 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | True | False | 46.662 | 35.439 | 0.330 | 0.935 | 2.760 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 47.249 | 35.572 | 0.252 | 0.758 | 2.870 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | True | False | 53.170 | 38.299 | 0.334 | 0.862 | 3.916 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 48.338 | 36.966 | 0.350 | 1.038 | 3.617 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 51.239 | 38.633 | 0.317 | 0.937 | 4.095 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 48.861 | 35.455 | 0.309 | 0.907 | 2.934 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 52.529 | 38.795 | 0.309 | 0.964 | 2.920 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 47.300 | 37.450 | 0.314 | 0.980 | 2.718 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 52.726 | 38.635 | 0.310 | 0.958 | 2.827 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 72.731 | 59.470 | 0.563 | 0.763 | 0.791 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 64.071 | 51.125 | 0.567 | 0.920 | 1.923 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 51.364 | 38.800 | 0.236 | 0.857 | 2.603 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | True | False | 50.559 | 40.131 | 0.408 | 1.073 | 3.354 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 49.831 | 40.231 | 0.296 | 0.933 | 2.929 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 47.526 | 35.711 | 0.333 | 0.934 | 2.830 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 49.499 | 37.239 | 0.375 | 1.091 | 3.964 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 53.089 | 36.797 | 0.324 | 0.982 | 3.186 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.572 | 5.829 | 3.429 | 6.499 | 2.793 | 6.696 |
| vx_err_rms | 21 | 2.972 | 2.929 | 1.923 | 3.964 | 0.7909 | 4.095 |
| pitch_abs_max | 21 | 0.2831 | 0.2827 | 0.1975 | 0.3389 | 0.1743 | 0.3637 |
| saturated_frac_worst_joint | 21 | 0.2036 | 0.1788 | 0.162 | 0.4463 | 0.1594 | 0.4507 |
| energy_J | 21 | 1.523e+04 | 1.411e+04 | 3151 | 2.369e+04 | 2591 | 2.544e+04 |
| action_score_mean_0_100 | 21 | 51.95 | 50.56 | 46.66 | 64.07 | 45.84 | 72.73 |
| action_score_p10_0_100 | 21 | 39.47 | 38.33 | 35.44 | 51.12 | 35.07 | 59.47 |
| mean_vx_body_mps | 21 | 5.578 | 5.832 | 3.44 | 6.508 | 2.799 | 6.703 |
| max_sustained_forward_2s_mps | 21 | 6.942 | 7.139 | 4.081 | 8.033 | 3.326 | 8.098 |
| cot_abs | 21 | 0.9282 | 0.9337 | 0.7627 | 1.073 | 0.7584 | 1.091 |
| cot_positive | 21 | 0.6332 | 0.6335 | 0.5118 | 0.7406 | 0.5051 | 0.7431 |
| cot_signed | 21 | 0.3383 | 0.3173 | 0.2372 | 0.5626 | 0.2362 | 0.5666 |
| finish_cot_abs | 10 | 0.933 | 0.9694 | 0.7773 | 1.056 | 0.7641 | 1.09 |
| finish_cot_signed | 10 | 0.3597 | 0.3125 | 0.2381 | 0.5664 | 0.2371 | 0.5687 |
| finish_100m_s | 8 | 17.22 | 17.14 | 16.03 | 18.55 | 15.93 | 18.93 |
| time_to_80pct_command_s | 19 | 4.013 | 4.471 | 1.446 | 5.64 | 0.5875 | 8.083 |
| max_command_overspeed_mps | 21 | 0.03706 | 0 | 0 | 0.01325 | 0 | 0.7649 |
