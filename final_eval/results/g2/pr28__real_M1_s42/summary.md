# Backtest: 20261128T204827Z

- Mode: **nominal**
- Started: 2026-11-28T20:48:27+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 18/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13103; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.802/100.
- Grades: GOOD 503, WATCH 6274, POOR 6326.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 47.523 | 0.500 |
| Body stability | 82.646 | 0.250 |
| Action smoothness | 16.242 | 0.100 |
| Actuator headroom | 98.365 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 7.095 m/s | 1.003 |
| speed_terrain | 19 | 10.5% | 5.998 m/s | 1.005 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 8 |
| safety:self_collision | 3 |
| terrain_coverage_exit | 5 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 3 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 62.001 | 52.823 | 0.346 | 1.086 | 3.093 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 62.262 | 53.659 | 0.273 | 0.920 | 3.339 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 56.376 | 45.883 | 0.332 | 1.066 | 2.818 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 60.906 | 49.743 | 0.321 | 0.867 | 4.305 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 57.486 | 46.732 | 0.352 | 1.142 | 2.379 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 58.114 | 49.169 | 0.316 | 0.991 | 2.640 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | False | False | 57.071 | 45.784 | n/a | n/a | 7.183 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 60.107 | 51.992 | 0.332 | 0.947 | 4.075 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | False | False | 63.334 | 54.184 | n/a | n/a | 5.624 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | False | False | 59.210 | 45.022 | n/a | n/a | 4.205 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 59.925 | 49.836 | 0.332 | 1.115 | 2.658 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 61.018 | 51.682 | 0.333 | 1.035 | 3.144 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 60.578 | 50.450 | 0.327 | 1.059 | 2.782 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 73.352 | 59.711 | 0.568 | 0.765 | 0.790 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 62.727 | 50.688 | 0.562 | 0.899 | 1.903 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 57.066 | 46.660 | 0.268 | 0.985 | 2.400 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 60.698 | 52.789 | 0.415 | 1.169 | 4.078 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 55.897 | 45.974 | 0.309 | 0.995 | 3.116 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 68.978 | 46.881 | 0.315 | 1.029 | 2.588 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 66.250 | 45.579 | 0.348 | 0.956 | 3.840 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 56.006 | 43.821 | 0.336 | 1.065 | 3.169 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.848 | 5.452 | 2.766 | 6.555 | 1.351 | 7.015 |
| vx_err_rms | 21 | 3.34 | 3.116 | 1.903 | 5.624 | 0.7901 | 7.183 |
| pitch_abs_max | 21 | 0.18 | 0.1622 | 0.1385 | 0.2425 | 0.1289 | 0.2526 |
| saturated_frac_worst_joint | 21 | 0.2328 | 0.2157 | 0.114 | 0.449 | 0.102 | 0.4793 |
| energy_J | 21 | 1.596e+04 | 1.673e+04 | 2597 | 2.69e+04 | 352.8 | 2.945e+04 |
| action_score_mean_0_100 | 21 | 60.92 | 60.58 | 56.01 | 68.98 | 55.9 | 73.35 |
| action_score_p10_0_100 | 21 | 49.48 | 49.74 | 45.02 | 54.18 | 43.82 | 59.71 |
| mean_vx_body_mps | 21 | 4.853 | 5.456 | 2.771 | 6.563 | 1.391 | 7.021 |
| max_sustained_forward_2s_mps | 21 | 6.102 | 6.583 | 3.271 | 8.085 | 0 | 8.1 |
| cot_abs | 18 | 1.005 | 1.012 | 0.8515 | 1.146 | 0.7646 | 1.169 |
| cot_positive | 18 | 0.6799 | 0.6779 | 0.5961 | 0.7538 | 0.5937 | 0.7921 |
| cot_signed | 18 | 0.3547 | 0.3324 | 0.272 | 0.563 | 0.2681 | 0.5683 |
| finish_cot_abs | 10 | 1.029 | 1.048 | 0.8272 | 1.203 | 0.7661 | 1.258 |
| finish_cot_signed | 10 | 0.3818 | 0.3388 | 0.2744 | 0.567 | 0.2716 | 0.5694 |
| finish_100m_s | 8 | 18.3 | 17.99 | 16.01 | 21.93 | 15.77 | 23.67 |
| time_to_80pct_command_s | 16 | 4.341 | 3.051 | 1.3 | 10.07 | 0.5865 | 13.13 |
| max_command_overspeed_mps | 21 | 0.03831 | 0 | 0 | 0.04011 | 0 | 0.7644 |
