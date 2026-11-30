# Backtest: 20261130T185719Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:19+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14722; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 58.530/100.
- Grades: GOOD 474, WATCH 5297, POOR 8951.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 41.196 | 0.500 |
| Body stability | 85.332 | 0.250 |
| Action smoothness | 17.578 | 0.100 |
| Actuator headroom | 98.944 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.797 m/s | 0.816 |
| speed_terrain | 19 | 10.5% | 5.825 m/s | 0.862 |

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
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 61.004 | 51.604 | 0.321 | 0.947 | 3.421 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 53.718 | 47.275 | 0.232 | 0.685 | 3.394 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 58.598 | 47.261 | 0.322 | 0.799 | 3.876 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 54.582 | 45.073 | 0.300 | 0.856 | 3.976 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 55.796 | 44.886 | 0.301 | 0.810 | 3.083 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 55.522 | 44.348 | 0.247 | 0.683 | 3.010 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 57.520 | 44.267 | 0.323 | 0.784 | 4.012 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 55.996 | 45.680 | 0.294 | 0.853 | 3.750 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 56.148 | 47.328 | 0.278 | 0.728 | 4.393 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 55.137 | 43.121 | 0.301 | 0.786 | 3.377 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 59.396 | 50.724 | 0.313 | 0.950 | 3.360 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 61.163 | 51.879 | 0.318 | 0.946 | 3.387 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 61.194 | 52.081 | 0.318 | 0.948 | 3.383 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 73.463 | 61.048 | 0.563 | 0.761 | 0.787 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 63.324 | 51.259 | 0.561 | 0.904 | 1.903 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 57.252 | 46.998 | 0.230 | 0.774 | 2.791 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 56.335 | 50.288 | 0.434 | 1.107 | 4.335 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 53.482 | 46.381 | 0.293 | 0.917 | 3.207 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 67.799 | 44.871 | 0.295 | 0.863 | 2.812 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 62.716 | 45.370 | 0.327 | 0.931 | 3.618 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 58.119 | 48.819 | 0.339 | 0.981 | 3.651 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.787 | 5.072 | 3.244 | 5.83 | 2.769 | 5.931 |
| vx_err_rms | 21 | 3.311 | 3.387 | 1.903 | 4.335 | 0.7875 | 4.393 |
| pitch_abs_max | 21 | 0.1778 | 0.1772 | 0.1369 | 0.2243 | 0.08064 | 0.2404 |
| saturated_frac_worst_joint | 21 | 0.2231 | 0.2031 | 0.1197 | 0.4396 | 0.1143 | 0.4972 |
| energy_J | 21 | 1.413e+04 | 1.13e+04 | 3102 | 2.314e+04 | 2588 | 2.746e+04 |
| action_score_mean_0_100 | 21 | 58.96 | 57.52 | 53.72 | 67.8 | 53.48 | 73.46 |
| action_score_p10_0_100 | 21 | 48.12 | 47.26 | 44.27 | 52.08 | 43.12 | 61.05 |
| mean_vx_body_mps | 21 | 4.791 | 5.075 | 3.244 | 5.836 | 2.775 | 5.935 |
| max_sustained_forward_2s_mps | 21 | 5.823 | 6.019 | 4.118 | 6.692 | 3.275 | 6.781 |
| cot_abs | 21 | 0.8578 | 0.8564 | 0.685 | 0.9812 | 0.6827 | 1.107 |
| cot_positive | 21 | 0.5934 | 0.579 | 0.4649 | 0.7324 | 0.4586 | 0.7708 |
| cot_signed | 21 | 0.3291 | 0.3134 | 0.2322 | 0.5605 | 0.2304 | 0.5634 |
| finish_cot_abs | 10 | 0.9193 | 0.9592 | 0.7234 | 1.103 | 0.6913 | 1.19 |
| finish_cot_signed | 10 | 0.3675 | 0.3236 | 0.2341 | 0.5638 | 0.234 | 0.5646 |
| finish_100m_s | 8 | 19.96 | 19.45 | 17.82 | 23.65 | 17.11 | 25.57 |
| time_to_80pct_command_s | 8 | 5.166 | 6.335 | 0.9195 | 8.345 | 0.5865 | 8.673 |
| max_command_overspeed_mps | 21 | 0.03465 | 0 | 0 | 0 | 0 | 0.7277 |
