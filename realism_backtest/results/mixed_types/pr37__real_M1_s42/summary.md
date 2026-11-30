# Backtest: 20261130T191818Z

- Mode: **nominal**
- Started: 2026-11-30T19:18:18+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 14 / 41 completed (34.1%; 95% CI 21.6%–49.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 11/41 attempted (execution errors count as failures)
- Instrumented safety passes: 26/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 22657; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 65.837/100.
- Grades: GOOD 3775, WATCH 11165, POOR 7717.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 48.651 | 0.500 |
| Body stability | 86.713 | 0.250 |
| Action smoothness | 51.878 | 0.100 |
| Actuator headroom | 97.633 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 26.8% | 3.766 m/s | 1.908 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 18 |
| safety:self_collision | 1 |
| safety:tilt_over_70_deg | 14 |
| tracking_tolerance_exceeded | 30 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |
| tilt_over_70_deg | 14 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 64.306 | 59.791 | 1.436 | 3.255 | 0.958 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | True | False | 58.186 | 52.709 | 13.867 | 18.490 | 2.443 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 63.469 | 59.505 | 0.778 | 2.263 | 0.964 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | True | False | 60.682 | 52.755 | 2.001 | 7.581 | 1.983 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | True | False | 63.606 | 57.645 | 1.908 | 3.827 | 1.441 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | True | 71.553 | 68.446 | 0.497 | 0.560 | 0.443 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | False | 56.714 | 44.795 | 0.429 | 0.823 | 1.225 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 67.348 | 60.364 | 0.350 | 0.438 | 0.515 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | False | 56.564 | 40.237 | 0.332 | 0.679 | 1.920 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | True | 83.049 | 74.542 | 0.386 | 0.512 | 0.325 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | True | 75.186 | 63.272 | 0.406 | 0.661 | 0.331 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | True | 79.130 | 69.555 | 0.433 | 0.674 | 0.291 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | True | 71.576 | 66.604 | 0.501 | 0.578 | 0.497 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | False | False | 58.959 | 48.134 | n/a | n/a | 3.117 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | True | 85.996 | 67.542 | 0.361 | 0.497 | 0.297 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | False | 56.183 | 44.875 | 0.425 | 0.827 | 1.802 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | False | 57.791 | 47.037 | 0.370 | 0.719 | 1.249 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 61.262 | 51.260 | n/a | n/a | 2.380 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 61.925 | 50.241 | n/a | n/a | 2.929 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 59.082 | 46.572 | n/a | n/a | 2.154 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 60.051 | 50.372 | n/a | n/a | 2.475 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 57.560 | 37.350 | n/a | n/a | 2.433 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 57.469 | 38.953 | n/a | n/a | 1.926 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 59.504 | 34.746 | n/a | n/a | 3.061 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 58.843 | 33.761 | n/a | n/a | 2.401 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 61.999 | 52.144 | n/a | n/a | 2.500 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | True | True | 86.033 | 74.286 | 0.317 | 0.335 | 0.697 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | True | 71.267 | 58.972 | 0.407 | 0.567 | 0.875 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | False | False | 57.254 | 47.298 | n/a | n/a | 1.257 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 57.717 | 46.376 | n/a | n/a | 2.027 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 57.421 | 42.809 | n/a | n/a | 2.559 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 58.371 | 48.947 | n/a | n/a | 2.357 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 61.970 | 42.296 | 0.420 | 1.054 | 3.433 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 72.911 | 46.360 | 0.410 | 1.076 | 2.525 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 90.854 | 85.237 | 0.283 | 0.366 | 0.207 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | False | 55.996 | 41.637 | 0.477 | 0.815 | 0.730 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | True | 61.972 | 45.405 | 0.486 | 0.690 | 0.497 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | False | False | 55.705 | 45.165 | n/a | n/a | 3.370 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 70.241 | 46.331 | 0.459 | 0.895 | 2.626 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 59.507 | 48.737 | 0.319 | 0.731 | 3.732 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 60.556 | 51.516 | 0.305 | 0.703 | 3.161 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 2.83 | 2.97 | 0.0822 | 4.886 | -0.03936 | 5.513 |
| vx_err_rms | 41 | 1.759 | 1.926 | 0.2966 | 3.37 | 0.2072 | 3.732 |
| pitch_abs_max | 41 | 0.5218 | 0.4023 | 0.1023 | 1.204 | 0.02718 | 1.219 |
| saturated_frac_worst_joint | 41 | 0.692 | 0.9406 | 0 | 0.9929 | 0 | 0.9967 |
| energy_J | 41 | 5892 | 4243 | 870.9 | 1.366e+04 | 583.8 | 2.319e+04 |
| action_score_mean_0_100 | 41 | 64.53 | 60.68 | 56.18 | 86 | 55.7 | 90.85 |
| action_score_p10_0_100 | 41 | 52.31 | 48.95 | 37.35 | 74.29 | 33.76 | 85.24 |
| mean_vx_body_mps | 41 | 2.834 | 2.97 | 0.08215 | 4.89 | -0.03936 | 5.521 |
| max_sustained_forward_2s_mps | 41 | 3.766 | 3.836 | 0.576 | 6.623 | 0.4949 | 7.1 |
| cot_abs | 26 | 1.908 | 0.7111 | 0.3839 | 6.643 | 0.3354 | 18.49 |
| cot_positive | 26 | 1.5 | 0.549 | 0.3433 | 4.31 | 0.3246 | 16.18 |
| cot_signed | 26 | 1.091 | 0.4229 | 0.3081 | 1.977 | 0.2834 | 13.87 |
| time_to_80pct_command_s | 40 | 2.095 | 2.219 | 0.2033 | 5.081 | 0.1465 | 6.283 |
| max_command_overspeed_mps | 41 | 0.5511 | 0.2937 | 0 | 2.308 | 0 | 3.363 |
