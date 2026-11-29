# Backtest: 20261129T083312Z

- Mode: **nominal**
- Started: 2026-11-29T08:33:12+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 21/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13262; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 52.870/100.
- Grades: GOOD 441, WATCH 2992, POOR 9829.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 32.865 | 0.500 |
| Body stability | 80.593 | 0.250 |
| Action smoothness | 15.007 | 0.100 |
| Actuator headroom | 98.593 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.996 m/s | 0.868 |
| speed_terrain | 19 | 10.5% | 6.960 m/s | 0.923 |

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
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 51.692 | 38.880 | 0.310 | 0.955 | 2.793 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 51.356 | 38.184 | 0.235 | 0.780 | 3.084 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 47.182 | 35.463 | 0.286 | 0.879 | 2.663 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 48.170 | 37.266 | 0.358 | 1.055 | 3.724 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 52.410 | 35.674 | 0.302 | 0.855 | 3.186 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 46.585 | 35.765 | 0.248 | 0.756 | 2.778 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 57.282 | 41.212 | 0.324 | 0.809 | 4.134 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 47.808 | 36.685 | 0.321 | 0.999 | 3.418 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 49.912 | 38.090 | 0.289 | 0.886 | 3.840 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 48.452 | 35.330 | 0.341 | 0.936 | 3.114 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 51.488 | 38.694 | 0.305 | 0.959 | 2.611 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 52.120 | 39.730 | 0.309 | 0.950 | 2.772 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 53.816 | 39.878 | 0.318 | 0.947 | 3.126 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 73.352 | 59.711 | 0.568 | 0.765 | 0.790 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 62.727 | 50.688 | 0.562 | 0.899 | 1.903 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 53.399 | 40.214 | 0.235 | 0.795 | 2.783 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 54.074 | 41.369 | 0.412 | 1.082 | 3.673 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 50.204 | 38.956 | 0.281 | 0.902 | 2.797 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 60.204 | 36.541 | 0.312 | 0.991 | 2.567 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 57.415 | 37.295 | 0.344 | 1.086 | 3.442 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 49.881 | 37.204 | 0.327 | 0.981 | 3.094 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.39 | 5.743 | 3.444 | 6.408 | 2.766 | 6.566 |
| vx_err_rms | 21 | 2.966 | 3.084 | 1.903 | 3.84 | 0.7901 | 4.134 |
| pitch_abs_max | 21 | 0.2868 | 0.2727 | 0.2092 | 0.3775 | 0.2051 | 0.4147 |
| saturated_frac_worst_joint | 21 | 0.2014 | 0.1803 | 0.1053 | 0.449 | 0.1033 | 0.4793 |
| energy_J | 21 | 1.519e+04 | 1.345e+04 | 3080 | 2.257e+04 | 2597 | 2.66e+04 |
| action_score_mean_0_100 | 21 | 53.31 | 51.69 | 47.18 | 62.73 | 46.59 | 73.35 |
| action_score_p10_0_100 | 21 | 39.66 | 38.18 | 35.46 | 50.69 | 35.33 | 59.71 |
| mean_vx_body_mps | 21 | 5.394 | 5.747 | 3.451 | 6.414 | 2.771 | 6.574 |
| max_sustained_forward_2s_mps | 21 | 6.964 | 7.285 | 4.077 | 7.944 | 3.271 | 8.054 |
| cot_abs | 21 | 0.9174 | 0.9358 | 0.7646 | 1.082 | 0.756 | 1.086 |
| cot_positive | 21 | 0.6251 | 0.6325 | 0.5076 | 0.7304 | 0.502 | 0.7467 |
| cot_signed | 21 | 0.3328 | 0.3124 | 0.2351 | 0.562 | 0.2348 | 0.5683 |
| finish_cot_abs | 10 | 0.9197 | 0.9544 | 0.7748 | 1.064 | 0.7661 | 1.141 |
| finish_cot_signed | 10 | 0.3593 | 0.3116 | 0.2369 | 0.567 | 0.2367 | 0.5694 |
| finish_100m_s | 8 | 17.54 | 17.1 | 16.22 | 20.1 | 16 | 21.15 |
| time_to_80pct_command_s | 20 | 4.021 | 4.412 | 1.49 | 5.443 | 0.5865 | 7.096 |
| max_command_overspeed_mps | 21 | 0.03831 | 0 | 0 | 0.04011 | 0 | 0.7644 |
