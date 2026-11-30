# Backtest: 20261130T185739Z

- Mode: **nominal**
- Started: 2026-11-30T18:57:39+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 19; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 16/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 12313; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.829/100.
- Grades: GOOD 33, WATCH 4663, POOR 7617.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 39.232 | 0.500 |
| Body stability | 82.213 | 0.250 |
| Action smoothness | 22.123 | 0.100 |
| Actuator headroom | 96.314 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.179 m/s | 0.778 |
| speed_terrain | 19 | 5.3% | 5.112 m/s | 0.858 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 8 |
| insufficient_progress | 8 |
| safety:self_collision | 5 |
| terrain_coverage_exit | 5 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 5 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 57.312 | 45.474 | 0.406 | 0.852 | 3.607 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 57.911 | 46.300 | 0.303 | 0.705 | 3.534 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | False | False | 52.716 | 43.983 | n/a | n/a | 6.279 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | False | False | 54.611 | 45.166 | n/a | n/a | 5.140 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | False | False | 52.070 | 43.572 | n/a | n/a | 6.316 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 57.240 | 46.906 | 0.305 | 0.694 | 3.512 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | False | False | 55.695 | 43.798 | n/a | n/a | 7.188 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | True | False | 56.104 | 44.565 | 0.370 | 0.846 | 4.258 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 58.642 | 51.340 | 0.360 | 0.806 | 4.699 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | True | False | 55.383 | 44.158 | 0.372 | 0.898 | 3.407 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 56.438 | 46.254 | 0.360 | 0.833 | 3.096 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 57.793 | 45.538 | 0.400 | 0.852 | 3.539 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 57.133 | 45.307 | 0.410 | 0.856 | 3.634 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 66.878 | 57.529 | 0.589 | 0.787 | 0.794 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 64.827 | 52.295 | 0.588 | 0.950 | 2.131 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | False | False | 54.329 | 40.836 | n/a | n/a | 2.745 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | True | False | 55.619 | 45.400 | 0.458 | 0.910 | 3.392 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 53.992 | 44.066 | 0.370 | 0.821 | 3.373 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 56.117 | 42.740 | 0.374 | 0.896 | 3.376 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 56.156 | 44.734 | 0.409 | 0.990 | 4.526 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 56.043 | 42.963 | 0.392 | 0.868 | 3.360 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.415 | 5.028 | 2.288 | 5.624 | 1.345 | 6.573 |
| vx_err_rms | 21 | 3.9 | 3.534 | 2.131 | 6.316 | 0.7938 | 7.188 |
| pitch_abs_max | 21 | 0.2504 | 0.2334 | 0.1478 | 0.3389 | 0.1431 | 0.4835 |
| saturated_frac_worst_joint | 21 | 0.8574 | 0.9085 | 0.603 | 0.9609 | 0.5792 | 0.9634 |
| energy_J | 21 | 1.164e+04 | 1.01e+04 | 1216 | 2.062e+04 | 335.7 | 2.35e+04 |
| action_score_mean_0_100 | 21 | 56.81 | 56.12 | 52.72 | 64.83 | 52.07 | 66.88 |
| action_score_p10_0_100 | 21 | 45.85 | 45.17 | 42.74 | 52.3 | 40.84 | 57.53 |
| mean_vx_body_mps | 21 | 4.423 | 5.031 | 2.315 | 5.628 | 1.389 | 6.583 |
| max_sustained_forward_2s_mps | 21 | 5.214 | 5.929 | 0 | 7.466 | 0 | 8.087 |
| cot_abs | 16 | 0.8476 | 0.8519 | 0.7018 | 0.9599 | 0.6937 | 0.9896 |
| cot_positive | 16 | 0.6259 | 0.6296 | 0.5026 | 0.7166 | 0.4992 | 0.7691 |
| cot_signed | 16 | 0.4041 | 0.3829 | 0.3043 | 0.5884 | 0.3031 | 0.5887 |
| finish_cot_abs | 10 | 0.8489 | 0.8543 | 0.6995 | 0.9923 | 0.693 | 1.029 |
| finish_cot_signed | 10 | 0.4299 | 0.4042 | 0.3043 | 0.5868 | 0.3043 | 0.5872 |
| finish_100m_s | 8 | 19.85 | 19.63 | 18.84 | 21.1 | 18.57 | 21.14 |
| time_to_80pct_command_s | 12 | 3.209 | 3.363 | 1.303 | 5.393 | 0.5485 | 6.13 |
| max_command_overspeed_mps | 21 | 0.04985 | 0 | 0 | 0.3772 | 0 | 0.418 |
