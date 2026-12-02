# Backtest: 20261130T185639Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 19; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 17/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13911; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.504/100.
- Grades: GOOD 207, WATCH 5061, POOR 8643.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 37.671 | 0.500 |
| Body stability | 83.034 | 0.250 |
| Action smoothness | 24.471 | 0.100 |
| Actuator headroom | 96.422 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.136 m/s | 0.777 |
| speed_terrain | 19 | 5.3% | 5.602 m/s | 0.889 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 8 |
| safety:self_collision | 4 |
| terrain_coverage_exit | 6 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 4 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 55.978 | 44.459 | 0.426 | 0.862 | 3.807 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 57.003 | 45.752 | 0.301 | 0.691 | 3.451 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 52.149 | 41.519 | 0.381 | 0.952 | 3.576 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | False | False | 46.844 | 36.855 | n/a | n/a | 6.633 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 53.810 | 42.798 | 0.378 | 0.904 | 3.468 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 57.251 | 45.671 | 0.283 | 0.673 | 3.725 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 54.541 | 44.713 | 0.447 | 1.014 | 3.973 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | False | False | 56.631 | 47.175 | n/a | n/a | 4.786 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 59.684 | 49.105 | 0.350 | 0.817 | 4.588 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | False | False | 57.586 | 45.465 | n/a | n/a | 4.307 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 58.035 | 45.556 | 0.385 | 0.808 | 3.773 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 54.890 | 44.191 | 0.410 | 0.962 | 3.725 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 55.904 | 44.622 | 0.425 | 0.857 | 3.798 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 64.630 | 53.625 | 0.594 | 0.817 | 0.789 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 64.165 | 52.602 | 0.608 | 1.001 | 2.303 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 56.098 | 44.049 | 0.316 | 0.707 | 3.511 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 54.953 | 44.392 | 0.486 | 1.023 | 4.247 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 52.926 | 43.460 | 0.364 | 0.848 | 3.548 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 56.853 | 43.682 | 0.410 | 0.971 | 3.743 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 62.981 | 43.579 | 0.386 | 0.976 | 3.619 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | False | False | 59.114 | 48.712 | n/a | n/a | 4.457 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.379 | 4.787 | 2.653 | 5.253 | 1.927 | 5.371 |
| vx_err_rms | 21 | 3.801 | 3.743 | 2.303 | 4.786 | 0.7885 | 6.633 |
| pitch_abs_max | 21 | 0.2862 | 0.2546 | 0.216 | 0.4011 | 0.207 | 0.4195 |
| saturated_frac_worst_joint | 21 | 0.8046 | 0.8314 | 0.4963 | 0.9607 | 0.4083 | 0.9626 |
| energy_J | 21 | 1.251e+04 | 9644 | 2751 | 2.262e+04 | 2606 | 2.838e+04 |
| action_score_mean_0_100 | 21 | 56.76 | 56.63 | 52.15 | 64.17 | 46.84 | 64.63 |
| action_score_p10_0_100 | 21 | 45.33 | 44.62 | 41.52 | 52.6 | 36.86 | 53.63 |
| mean_vx_body_mps | 21 | 4.384 | 4.791 | 2.658 | 5.258 | 1.935 | 5.378 |
| max_sustained_forward_2s_mps | 21 | 5.653 | 5.952 | 3.112 | 6.694 | 1.976 | 6.726 |
| cot_abs | 17 | 0.8755 | 0.8621 | 0.6877 | 1.016 | 0.6735 | 1.023 |
| cot_positive | 17 | 0.6421 | 0.6443 | 0.4925 | 0.7647 | 0.4783 | 0.8045 |
| cot_signed | 17 | 0.4088 | 0.386 | 0.2972 | 0.5969 | 0.2831 | 0.6081 |
| finish_cot_abs | 10 | 0.9012 | 0.8874 | 0.7025 | 1.13 | 0.6893 | 1.238 |
| finish_cot_signed | 10 | 0.4517 | 0.4236 | 0.3098 | 0.6 | 0.2999 | 0.607 |
| finish_100m_s | 8 | 21.77 | 20.94 | 19.25 | 26.04 | 18.97 | 27.94 |
| time_to_80pct_command_s | 17 | 4.922 | 4.589 | 2.534 | 7.923 | 0.542 | 8.364 |
| max_command_overspeed_mps | 21 | 0.0358 | 0 | 0 | 0.3581 | 0 | 0.3937 |
