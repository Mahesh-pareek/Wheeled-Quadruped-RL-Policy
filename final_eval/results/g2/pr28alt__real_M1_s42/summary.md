# Backtest: 20261128T205009Z

- Mode: **nominal**
- Started: 2026-11-28T20:50:09+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14584; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 58.263/100.
- Grades: GOOD 472, WATCH 4860, POOR 9252.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 40.729 | 0.500 |
| Body stability | 85.231 | 0.250 |
| Action smoothness | 17.487 | 0.100 |
| Actuator headroom | 98.943 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.823 m/s | 0.814 |
| speed_terrain | 19 | 10.5% | 5.895 m/s | 0.863 |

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
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 60.722 | 51.512 | 0.319 | 0.944 | 3.438 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 54.325 | 47.476 | 0.232 | 0.684 | 3.375 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 56.695 | 45.228 | 0.307 | 0.822 | 3.261 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 57.464 | 47.449 | 0.312 | 0.868 | 4.025 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 56.486 | 44.667 | 0.303 | 0.815 | 3.077 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 57.368 | 46.299 | 0.255 | 0.684 | 3.226 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 57.673 | 46.528 | 0.328 | 0.782 | 4.020 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 55.665 | 45.406 | 0.293 | 0.852 | 3.761 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 56.696 | 48.002 | 0.273 | 0.717 | 4.377 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 54.683 | 43.435 | 0.301 | 0.786 | 3.373 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 58.213 | 49.651 | 0.314 | 0.942 | 3.498 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 58.686 | 48.962 | 0.318 | 0.952 | 3.389 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 60.607 | 51.222 | 0.318 | 0.954 | 3.381 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 73.352 | 59.711 | 0.568 | 0.765 | 0.790 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 62.727 | 50.688 | 0.562 | 0.899 | 1.903 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 57.315 | 47.561 | 0.225 | 0.772 | 2.676 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 56.394 | 50.794 | 0.435 | 1.092 | 4.345 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 52.795 | 46.341 | 0.291 | 0.911 | 3.186 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 67.626 | 46.218 | 0.291 | 0.861 | 2.764 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 62.518 | 45.696 | 0.323 | 0.928 | 3.642 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 56.104 | 46.815 | 0.339 | 0.994 | 3.572 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.821 | 5.095 | 3.219 | 5.758 | 2.766 | 6.084 |
| vx_err_rms | 21 | 3.289 | 3.381 | 1.903 | 4.345 | 0.7901 | 4.377 |
| pitch_abs_max | 21 | 0.175 | 0.176 | 0.148 | 0.2237 | 0.07876 | 0.2412 |
| saturated_frac_worst_joint | 21 | 0.2227 | 0.2015 | 0.1143 | 0.449 | 0.1063 | 0.4793 |
| energy_J | 21 | 1.405e+04 | 1.018e+04 | 3080 | 2.335e+04 | 2597 | 2.673e+04 |
| action_score_mean_0_100 | 21 | 58.77 | 57.37 | 54.32 | 67.63 | 52.79 | 73.35 |
| action_score_p10_0_100 | 21 | 48.08 | 47.45 | 44.67 | 51.51 | 43.44 | 59.71 |
| mean_vx_body_mps | 21 | 4.825 | 5.098 | 3.219 | 5.764 | 2.771 | 6.087 |
| max_sustained_forward_2s_mps | 21 | 5.888 | 5.983 | 4.077 | 6.717 | 3.271 | 6.885 |
| cot_abs | 21 | 0.8582 | 0.8614 | 0.684 | 0.9936 | 0.684 | 1.092 |
| cot_positive | 21 | 0.5936 | 0.5902 | 0.4693 | 0.7304 | 0.458 | 0.7634 |
| cot_signed | 21 | 0.3289 | 0.3124 | 0.2321 | 0.562 | 0.2248 | 0.5683 |
| finish_cot_abs | 10 | 0.9156 | 0.9569 | 0.7249 | 1.09 | 0.6912 | 1.158 |
| finish_cot_signed | 10 | 0.3667 | 0.3231 | 0.2311 | 0.567 | 0.2283 | 0.5694 |
| finish_100m_s | 8 | 19.95 | 19.49 | 17.53 | 23.51 | 16.69 | 25.3 |
| time_to_80pct_command_s | 8 | 5.943 | 6.635 | 0.9193 | 9.322 | 0.5865 | 9.854 |
| max_command_overspeed_mps | 21 | 0.03831 | 0 | 0 | 0.04011 | 0 | 0.7644 |
