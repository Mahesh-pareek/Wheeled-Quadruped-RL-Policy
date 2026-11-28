# Backtest: 20261128T205423Z

- Mode: **nominal**
- Started: 2026-11-28T20:54:23+00:00
- Cases: 21/21 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 21 completed (0.0%; 95% CI 0.0%–15.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/21 attempted (execution errors count as failures)
- Instrumented safety passes: 15/21
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 13193; unobserved final actions: 21; invalid-state rows: 0.
- Mean action outcome score: 56.768/100.
- Grades: GOOD 242, WATCH 4785, POOR 8166.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 38.467 | 0.500 |
| Body stability | 82.748 | 0.250 |
| Action smoothness | 23.905 | 0.100 |
| Actuator headroom | 96.380 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| dash | 2 | 0.0% | 6.143 m/s | 0.775 |
| speed_terrain | 19 | 5.3% | 5.611 m/s | 0.855 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 9 |
| insufficient_progress | 7 |
| safety:self_collision | 6 |
| terrain_coverage_exit | 4 |
| tracking_tolerance_exceeded | 20 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 6 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_fullstick_dash_8-5_0kg__realistic_t001` | completed | 1703016420 | True | False | 55.744 | 44.587 | 0.422 | 0.858 | 3.771 |
| `0002_fullstick_dash_8-5_5kg__realistic_t001` | completed | 2028394906 | True | False | 56.890 | 45.898 | 0.299 | 0.692 | 3.428 |
| `0003_holdout_adv_grass_dash_0kg__realistic_t001` | completed | 2905567963 | False | False | 52.626 | 40.671 | n/a | n/a | 3.910 |
| `0004_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 4273530033 | False | False | 46.842 | 36.849 | n/a | n/a | 6.633 |
| `0005_holdout_adv_grass_dash_0kg_t001` | completed | 1331674839 | True | False | 57.452 | 43.851 | 0.393 | 0.917 | 3.864 |
| `0006_holdout_adv_grass_dash_5kg_t001` | completed | 264963054 | True | False | 57.936 | 46.513 | 0.293 | 0.676 | 3.771 |
| `0007_holdout_adv_tussock_dash_0kg_t001` | completed | 99462627 | False | False | 54.885 | 42.169 | n/a | n/a | 3.828 |
| `0008_holdout_adv_marble_dash_0kg_t001` | completed | 415717236 | False | False | 54.894 | 41.991 | n/a | n/a | 4.440 |
| `0009_holdout_adv_marble_dash_5kg_t001` | completed | 2528675845 | True | False | 57.747 | 47.544 | 0.292 | 0.699 | 3.905 |
| `0010_holdout_adv_wet_patches_dash_0kg_t001` | completed | 134636921 | False | False | 56.273 | 43.420 | n/a | n/a | 3.945 |
| `0011_holdout_adv_grip_drop_dash_0kg_t001` | completed | 4003912942 | True | False | 56.970 | 46.912 | 0.359 | 0.881 | 3.652 |
| `0012_holdout_adv_root_3cm_dash_0kg_t001` | completed | 786655047 | True | False | 55.054 | 44.524 | 0.382 | 0.973 | 3.505 |
| `0013_holdout_adv_root_6cm_dash_0kg_t001` | completed | 2756522706 | True | False | 55.818 | 44.586 | 0.426 | 0.858 | 3.813 |
| `0014_holdout_adv_curb_10cm_3mps_t001` | completed | 3537614483 | True | True | 72.704 | 65.125 | 0.566 | 0.732 | 0.783 |
| `0015_holdout_adv_curb_10cm_5mps_t001` | completed | 3878341262 | True | False | 61.725 | 48.688 | 0.574 | 0.974 | 2.001 |
| `0016_holdout_adv_slope_-5_dash_0kg_t001` | completed | 1184071936 | True | False | 56.316 | 43.905 | 0.318 | 0.707 | 3.539 |
| `0017_holdout_adv_slope_-5_dash_0kg_t001` | completed | 2575432611 | False | False | 55.870 | 46.885 | n/a | n/a | 4.771 |
| `0018_holdout_adv_cross_slope_5_dash_0kg_t001` | completed | 4242681024 | True | False | 52.491 | 42.032 | 0.362 | 0.876 | 3.489 |
| `0019_holdout_adv_grass_full_stop_t001` | completed | 1581546915 | True | False | 54.706 | 41.584 | 0.418 | 0.999 | 3.904 |
| `0020_holdout_adv_marble_full_stop_t001` | completed | 3130907019 | True | False | 65.760 | 44.457 | 0.378 | 0.944 | 3.653 |
| `0021_holdout_adv_lane_change_7_t001` | completed | 3462634502 | True | False | 55.852 | 43.481 | 0.380 | 0.885 | 4.041 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 21 | 4.442 | 4.837 | 2.725 | 5.108 | 1.927 | 5.283 |
| vx_err_rms | 21 | 3.745 | 3.813 | 2.001 | 4.771 | 0.7832 | 6.633 |
| pitch_abs_max | 21 | 0.2841 | 0.2571 | 0.2231 | 0.4109 | 0.209 | 0.4664 |
| saturated_frac_worst_joint | 21 | 0.7957 | 0.7739 | 0.4976 | 0.9772 | 0.4273 | 0.9844 |
| energy_J | 21 | 1.2e+04 | 1.105e+04 | 2614 | 2.254e+04 | 2469 | 2.318e+04 |
| action_score_mean_0_100 | 21 | 56.88 | 55.87 | 52.49 | 65.76 | 46.84 | 72.7 |
| action_score_p10_0_100 | 21 | 45.03 | 44.46 | 40.67 | 48.69 | 36.85 | 65.12 |
| mean_vx_body_mps | 21 | 4.448 | 4.843 | 2.729 | 5.111 | 1.935 | 5.287 |
| max_sustained_forward_2s_mps | 21 | 5.662 | 5.991 | 3.132 | 6.661 | 1.977 | 6.851 |
| cot_abs | 15 | 0.8447 | 0.8761 | 0.687 | 0.9814 | 0.6756 | 0.9988 |
| cot_positive | 15 | 0.6177 | 0.6401 | 0.4921 | 0.7282 | 0.4843 | 0.7739 |
| cot_signed | 15 | 0.3908 | 0.3802 | 0.2927 | 0.5681 | 0.2921 | 0.5739 |
| finish_cot_abs | 9 | 0.8666 | 0.9143 | 0.7019 | 0.9986 | 0.69 | 1.011 |
| finish_cot_signed | 9 | 0.4238 | 0.4178 | 0.3085 | 0.57 | 0.2983 | 0.5737 |
| finish_100m_s | 7 | 20.73 | 20.74 | 19.12 | 22.54 | 18.86 | 22.59 |
| time_to_80pct_command_s | 15 | 5.31 | 5.509 | 1.538 | 9.991 | 0.5495 | 13.37 |
| max_command_overspeed_mps | 21 | 0.03325 | 0 | 0 | 0.3051 | 0 | 0.3931 |
