# Backtest: 20261130T185639Z

- Mode: **nominal**
- Started: 2026-11-30T18:56:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 15/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 14683; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.581/100.
- Grades: GOOD 247, WATCH 7570, POOR 6866.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 44.171 | 0.500 |
| Body stability | 85.642 | 0.250 |
| Action smoothness | 23.161 | 0.100 |
| Actuator headroom | 98.456 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.348 m/s | 0.985 |
| speed_terrain | 19 | 10.5% | 5.171 m/s | 0.861 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 10 |
| insufficient_progress | 12 |
| safety:self_collision | 6 |
| terrain_coverage_exit | 5 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 6 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 61.049 | 52.336 | 0.335 | 0.985 | 4.025 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | False | False | 63.636 | 54.895 | n/a | n/a | 4.701 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 58.394 | 48.336 | 0.325 | 0.833 | 4.131 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | False | False | 56.045 | 48.418 | n/a | n/a | 4.376 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 58.637 | 49.102 | 0.306 | 0.803 | 3.909 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 56.792 | 48.611 | 0.252 | 0.712 | 4.219 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | False | False | 61.172 | 52.151 | n/a | n/a | 4.205 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 57.635 | 51.131 | 0.263 | 0.654 | 4.575 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | False | False | 63.061 | 53.676 | n/a | n/a | 5.084 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 57.202 | 46.680 | 0.301 | 0.806 | 3.913 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 61.722 | 53.087 | 0.330 | 0.969 | 4.134 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 61.204 | 52.295 | 0.335 | 0.979 | 4.053 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 61.200 | 51.724 | 0.330 | 0.971 | 4.028 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 70.190 | 58.340 | 0.572 | 0.792 | 0.825 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 61.710 | 49.743 | 0.569 | 0.928 | 1.946 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | False | False | 64.076 | 56.657 | n/a | n/a | 4.829 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 61.252 | 53.731 | 0.412 | 1.020 | 4.786 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 57.438 | 47.220 | 0.306 | 0.907 | 3.944 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | False | False | 57.770 | 46.882 | n/a | n/a | 4.675 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 65.006 | 47.568 | 0.292 | 0.765 | 3.896 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 59.956 | 47.619 | 0.339 | 0.911 | 4.382 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.104 | 4.328 | 2.769 | 4.79 | 2.545 | 4.831 |
| vx_err_rms | 21 | 4.03 | 4.134 | 1.946 | 4.829 | 0.8245 | 5.084 |
| pitch_abs_max | 21 | 0.2007 | 0.1865 | 0.1683 | 0.2527 | 0.1449 | 0.3179 |
| saturated_frac_worst_joint | 21 | 0.1998 | 0.1812 | 0.1079 | 0.4208 | 0.07633 | 0.453 |
| energy_J | 21 | 1.225e+04 | 9660 | 2856 | 2.45e+04 | 2698 | 2.62e+04 |
| action_score_mean_0_100 | 21 | 60.72 | 61.17 | 56.79 | 65.01 | 56.05 | 70.19 |
| action_score_p10_0_100 | 21 | 50.96 | 51.13 | 46.88 | 56.66 | 46.68 | 58.34 |
| mean_vx_body_mps | 21 | 4.108 | 4.332 | 2.774 | 4.795 | 2.545 | 4.838 |
| max_sustained_forward_2s_mps | 21 | 5.188 | 5.478 | 4.1 | 6.093 | 3.366 | 6.178 |
| cot_abs | 15 | 0.8689 | 0.9074 | 0.6945 | 0.9954 | 0.6536 | 1.02 |
| cot_positive | 15 | 0.61 | 0.6252 | 0.4747 | 0.7257 | 0.4582 | 0.7485 |
| cot_signed | 15 | 0.3512 | 0.3299 | 0.2594 | 0.5702 | 0.2516 | 0.5722 |
| finish_cot_abs | 8 | 0.9863 | 0.999 | 0.8413 | 1.099 | 0.7944 | 1.127 |
| finish_cot_signed | 8 | 0.4142 | 0.3519 | 0.3339 | 0.5727 | 0.3308 | 0.5742 |
| finish_100m_s | 6 | 23.99 | 23.08 | 22.28 | 27.92 | 22.14 | 29.38 |
| time_to_80pct_command_s | 6 | 5.018 | 6.526 | 0.8917 | 7.505 | 0.5965 | 7.668 |
| max_command_overspeed_mps | 21 | 0.03945 | 0 | 0 | 0 | 0 | 0.8285 |
