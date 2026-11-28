# Backtest: 20261128T204528Z

- Mode: **nominal**
- Started: 2026-11-28T20:45:28+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 17/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12920; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 57.567/100.
- Grades: GOOD 196, WATCH 5038, POOR 7686.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 40.437 | 0.500 |
| Body stability | 82.491 | 0.250 |
| Action smoothness | 22.880 | 0.100 |
| Actuator headroom | 96.250 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.214 m/s | 0.774 |
| speed_terrain | 19 | 10.5% | 5.307 m/s | 0.846 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 7 |
| safety:self_collision | 4 |
| terrain_coverage_exit | 5 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 4 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 57.325 | 45.238 | 0.399 | 0.846 | 3.559 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 57.890 | 46.383 | 0.303 | 0.703 | 3.527 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | False | False | 52.716 | 43.982 | n/a | n/a | 6.279 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 57.006 | 44.471 | 0.337 | 0.789 | 3.586 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | False | False | 52.070 | 43.573 | n/a | n/a | 6.316 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 57.477 | 46.834 | 0.315 | 0.747 | 3.457 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | False | False | 55.762 | 43.936 | n/a | n/a | 7.184 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 57.528 | 45.976 | 0.367 | 0.826 | 4.046 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 58.726 | 51.394 | 0.360 | 0.806 | 4.707 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 58.626 | 45.386 | 0.374 | 0.856 | 3.410 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 56.982 | 45.949 | 0.369 | 0.822 | 3.141 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 54.729 | 41.097 | 0.400 | 1.081 | 3.329 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 57.255 | 45.373 | 0.409 | 0.854 | 3.630 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 71.544 | 65.954 | 0.556 | 0.699 | 0.770 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | True | 60.930 | 47.801 | 0.570 | 0.946 | 1.899 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 57.224 | 44.560 | 0.296 | 0.720 | 3.013 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | False | False | 56.526 | 46.158 | n/a | n/a | 3.322 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 53.441 | 44.021 | 0.372 | 0.819 | 3.430 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 56.896 | 44.482 | 0.386 | 0.873 | 3.406 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 64.887 | 45.791 | 0.412 | 1.004 | 3.779 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 55.799 | 42.278 | 0.379 | 0.848 | 3.212 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.461 | 5.136 | 2.288 | 5.694 | 1.349 | 5.833 |
| vx_err_rms | 21 | 3.762 | 3.457 | 1.899 | 6.316 | 0.7695 | 7.184 |
| pitch_abs_max | 21 | 0.2303 | 0.2262 | 0.1478 | 0.2757 | 0.1431 | 0.323 |
| saturated_frac_worst_joint | 21 | 0.8504 | 0.8883 | 0.5792 | 0.9825 | 0.462 | 0.9908 |
| energy_J | 21 | 1.222e+04 | 1.251e+04 | 1216 | 2.052e+04 | 339.6 | 2.522e+04 |
| action_score_mean_0_100 | 21 | 57.68 | 57.22 | 52.72 | 64.89 | 52.07 | 71.54 |
| action_score_p10_0_100 | 21 | 46.22 | 45.37 | 42.28 | 51.39 | 41.1 | 65.95 |
| mean_vx_body_mps | 21 | 4.468 | 5.14 | 2.315 | 5.698 | 1.398 | 5.837 |
| max_sustained_forward_2s_mps | 21 | 5.393 | 6.344 | 0 | 7.802 | 0 | 8.117 |
| cot_abs | 17 | 0.8375 | 0.8258 | 0.7021 | 1.019 | 0.6994 | 1.081 |
| cot_positive | 17 | 0.6131 | 0.6133 | 0.5072 | 0.7438 | 0.5028 | 0.7582 |
| cot_signed | 17 | 0.3886 | 0.3737 | 0.3015 | 0.5589 | 0.2963 | 0.5702 |
| finish_cot_abs | 10 | 0.8441 | 0.8498 | 0.7012 | 1.029 | 0.6972 | 1.096 |
| finish_cot_signed | 10 | 0.4084 | 0.3991 | 0.3002 | 0.5632 | 0.2969 | 0.5706 |
| finish_100m_s | 8 | 19.34 | 19.43 | 17.82 | 20.65 | 17.17 | 21.07 |
| time_to_80pct_command_s | 16 | 4.211 | 3.588 | 1.383 | 8.783 | 0.5175 | 8.858 |
| max_command_overspeed_mps | 21 | 0.04836 | 0 | 0 | 0.3297 | 0 | 0.4085 |
