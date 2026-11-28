# Backtest: 20261128T205613Z

- Mode: **nominal**
- Started: 2026-11-28T20:56:13+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/21 attempted (execution errors count as failures)
- Instrumented safety passes: 19/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13953; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.585/100.
- Grades: GOOD 237, WATCH 4896, POOR 8820.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 41.377 | 0.500 |
| Body stability | 79.871 | 0.250 |
| Action smoothness | 18.260 | 0.100 |
| Actuator headroom | 94.017 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.542 m/s | 0.836 |
| speed_terrain | 19 | 0.0% | 5.899 m/s | 0.926 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 5 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 7 |
| tracking_tolerance_exceeded | 21 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 61.027 | 53.719 | 0.375 | 0.923 | 2.790 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 59.224 | 50.724 | 0.303 | 0.748 | 3.001 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | True | False | 53.352 | 43.107 | 0.408 | 0.937 | 3.687 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | True | False | 48.712 | 38.614 | 0.362 | 0.909 | 3.204 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 52.088 | 42.981 | 0.404 | 0.941 | 3.697 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 56.857 | 45.875 | 0.295 | 0.763 | 3.067 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | True | False | 52.285 | 42.398 | 0.420 | 0.997 | 3.690 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 44.757 | 35.228 | 0.441 | 1.029 | 4.034 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 54.432 | 45.328 | 0.308 | 0.780 | 3.296 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 51.875 | 41.478 | 0.357 | 0.891 | 3.196 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 60.526 | 52.659 | 0.366 | 0.909 | 2.759 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 60.288 | 52.423 | 0.378 | 0.925 | 2.830 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 60.449 | 52.290 | 0.374 | 0.923 | 2.790 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | False | False | 70.760 | 62.278 | n/a | n/a | 1.044 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | False | False | 63.123 | 55.413 | n/a | n/a | 2.423 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 58.068 | 46.742 | 0.281 | 0.823 | 2.301 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 60.546 | 53.456 | 0.492 | 1.040 | 3.462 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 54.616 | 44.575 | 0.353 | 0.909 | 2.805 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 64.995 | 44.508 | 0.361 | 0.968 | 2.865 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 48.013 | 36.760 | 0.470 | 1.063 | 4.223 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 57.641 | 45.878 | 0.400 | 0.942 | 3.108 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 5.239 | 5.654 | 3.084 | 6.037 | 2.654 | 6.676 |
| vx_err_rms | 21 | 3.061 | 3.067 | 2.301 | 4.034 | 1.044 | 4.223 |
| pitch_abs_max | 21 | 0.177 | 0.1814 | 0.1223 | 0.2487 | 0.1075 | 0.2747 |
| saturated_frac_worst_joint | 21 | 0.965 | 0.9993 | 0.6795 | 0.9994 | 0.6077 | 0.9995 |
| energy_J | 21 | 1.589e+04 | 1.706e+04 | 1865 | 2.218e+04 | 1283 | 2.476e+04 |
| action_score_mean_0_100 | 21 | 56.84 | 57.64 | 48.01 | 65 | 44.76 | 70.76 |
| action_score_p10_0_100 | 21 | 46.97 | 45.88 | 36.76 | 55.41 | 35.23 | 62.28 |
| mean_vx_body_mps | 21 | 5.246 | 5.661 | 3.096 | 6.043 | 2.668 | 6.683 |
| max_sustained_forward_2s_mps | 21 | 5.96 | 6.447 | 2.891 | 6.794 | 0 | 7.289 |
| cot_abs | 19 | 0.9169 | 0.9233 | 0.762 | 1.042 | 0.7485 | 1.063 |
| cot_positive | 19 | 0.6466 | 0.6491 | 0.5287 | 0.7663 | 0.5257 | 0.7668 |
| cot_signed | 19 | 0.3763 | 0.374 | 0.2932 | 0.4725 | 0.281 | 0.4923 |
| finish_cot_abs | 10 | 0.9014 | 0.9216 | 0.7618 | 1.02 | 0.7477 | 1.072 |
| finish_cot_signed | 10 | 0.3645 | 0.3703 | 0.2923 | 0.452 | 0.2839 | 0.5074 |
| finish_100m_s | 10 | 17.24 | 17.09 | 15.83 | 18.95 | 15.11 | 19.88 |
| time_to_80pct_command_s | 10 | 6.028 | 6.302 | 0.9558 | 11.49 | 0.668 | 12.39 |
| max_command_overspeed_mps | 21 | 0.03954 | 0 | 0 | 0.1361 | 0 | 0.6942 |
