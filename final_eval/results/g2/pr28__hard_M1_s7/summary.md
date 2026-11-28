# Backtest: 20261128T211631Z

- Mode: **nominal**
- Started: 2026-11-28T21:16:31+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 2/21 attempted (execution errors count as failures)
- Instrumented safety passes: 18/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 15693; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 60.904/100.
- Grades: GOOD 466, WATCH 7952, POOR 7275.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 44.502 | 0.500 |
| Body stability | 85.883 | 0.250 |
| Action smoothness | 24.160 | 0.100 |
| Actuator headroom | 98.443 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 5.356 m/s | 0.857 |
| speed_terrain | 19 | 10.5% | 5.255 m/s | 0.840 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 10 |
| safety:self_collision | 3 |
| terrain_coverage_exit | 6 |
| tracking_tolerance_exceeded | 19 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 3 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 2328193122 | True | False | 61.589 | 52.215 | 0.332 | 0.968 | 4.049 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 322376056 | True | False | 63.323 | 54.450 | 0.253 | 0.747 | 4.414 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 1179696251 | True | False | 58.740 | 49.787 | 0.318 | 0.816 | 4.094 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 56.231 | 49.490 | 0.282 | 0.740 | 4.480 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 3795041618 | False | False | 60.471 | 50.332 | n/a | n/a | 4.234 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 4029393431 | True | False | 57.737 | 48.488 | 0.257 | 0.711 | 4.307 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 3299184362 | False | False | 58.631 | 47.646 | n/a | n/a | 4.565 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 56.449 | 49.529 | 0.290 | 0.777 | 4.605 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 64.723 | 56.480 | 0.262 | 0.610 | 5.167 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 60.457 | 50.522 | 0.287 | 0.690 | 4.282 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 2401367560 | True | False | 60.375 | 51.233 | 0.326 | 0.968 | 4.007 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 2299212104 | True | False | 60.084 | 51.081 | 0.333 | 0.979 | 3.996 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 3577226190 | True | False | 61.301 | 52.328 | 0.335 | 0.980 | 4.055 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 69.787 | 57.614 | 0.566 | 0.803 | 0.831 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 2607400830 | True | True | 61.269 | 48.164 | 0.560 | 0.915 | 1.942 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 527574133 | True | False | 57.110 | 46.876 | 0.269 | 0.908 | 3.451 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 924328219 | False | False | 62.329 | 56.773 | n/a | n/a | 4.955 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 3509189557 | True | False | 56.541 | 46.225 | 0.316 | 1.022 | 3.637 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 422511887 | True | False | 69.400 | 46.627 | 0.292 | 0.850 | 3.416 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 65.315 | 47.757 | 0.290 | 0.765 | 3.916 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 2768661571 | True | False | 59.363 | 47.027 | 0.341 | 0.905 | 4.471 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.069 | 4.191 | 2.805 | 4.985 | 2.509 | 5.234 |
| vx_err_rms | 21 | 3.946 | 4.094 | 1.942 | 4.955 | 0.8314 | 5.167 |
| pitch_abs_max | 21 | 0.198 | 0.1919 | 0.1722 | 0.2313 | 0.1717 | 0.2949 |
| saturated_frac_worst_joint | 21 | 0.1993 | 0.1779 | 0.08633 | 0.4274 | 0.081 | 0.4632 |
| energy_J | 21 | 1.307e+04 | 8672 | 3130 | 2.404e+04 | 2738 | 2.499e+04 |
| action_score_mean_0_100 | 21 | 61.01 | 60.46 | 56.45 | 69.4 | 56.23 | 69.79 |
| action_score_p10_0_100 | 21 | 50.51 | 49.79 | 46.63 | 56.77 | 46.23 | 57.61 |
| mean_vx_body_mps | 21 | 4.072 | 4.193 | 2.81 | 4.988 | 2.509 | 5.237 |
| max_sustained_forward_2s_mps | 21 | 5.264 | 5.409 | 4.065 | 6.146 | 3.43 | 6.3 |
| cot_abs | 18 | 0.8419 | 0.833 | 0.6779 | 0.9866 | 0.6098 | 1.022 |
| cot_positive | 18 | 0.5851 | 0.5797 | 0.4767 | 0.6927 | 0.4358 | 0.7377 |
| cot_signed | 18 | 0.3283 | 0.3037 | 0.2562 | 0.5609 | 0.2534 | 0.5664 |
| finish_cot_abs | 9 | 0.9493 | 0.999 | 0.7899 | 1.051 | 0.7785 | 1.065 |
| finish_cot_signed | 9 | 0.3751 | 0.3454 | 0.2677 | 0.5656 | 0.264 | 0.5691 |
| finish_100m_s | 7 | 22.29 | 22.44 | 19.84 | 24.39 | 19.38 | 24.85 |
| time_to_80pct_command_s | 5 | 4.348 | 6.334 | 0.8354 | 6.516 | 0.6 | 6.517 |
| max_command_overspeed_mps | 21 | 0.03904 | 0 | 0 | 0 | 0 | 0.8198 |
