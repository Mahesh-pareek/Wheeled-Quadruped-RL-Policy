# Backtest: 20261130T191717Z

- Mode: **nominal**
- Started: 2026-11-30T19:17:17+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 12 / 41 completed (29.3%; 95% CI 17.6%–44.5%)

- Commands outside deploy.yaml bounds: 5; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 16/41 attempted (execution errors count as failures)
- Instrumented safety passes: 28/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 23645; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 66.870/100.
- Grades: GOOD 3906, WATCH 12921, POOR 6818.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 50.783 | 0.500 |
| Body stability | 87.291 | 0.250 |
| Action smoothness | 50.218 | 0.100 |
| Actuator headroom | 97.558 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 39.0% | 3.798 m/s | 2.378 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 18 |
| safety:self_collision | 1 |
| safety:tilt_over_70_deg | 12 |
| tracking_tolerance_exceeded | 25 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |
| tilt_over_70_deg | 12 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 64.306 | 59.791 | 1.436 | 3.255 | 0.958 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | True | False | 57.471 | 55.340 | 28.143 | 33.873 | 2.444 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 63.469 | 59.505 | 0.778 | 2.263 | 0.964 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | True | False | 60.682 | 52.755 | 2.001 | 7.581 | 1.983 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | True | False | 63.606 | 57.645 | 1.908 | 3.827 | 1.441 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | True | 62.472 | 52.156 | 0.524 | 0.743 | 0.474 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | True | 67.252 | 57.067 | 0.403 | 0.809 | 1.319 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 60.000 | 54.045 | 0.363 | 0.464 | 0.525 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | True | 64.698 | 56.724 | 0.271 | 0.656 | 1.533 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | True | 83.049 | 74.542 | 0.386 | 0.512 | 0.325 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | True | 75.186 | 63.272 | 0.406 | 0.661 | 0.331 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | True | 79.130 | 69.555 | 0.433 | 0.674 | 0.291 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | True | 64.107 | 59.812 | 0.518 | 0.615 | 0.506 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | True | 63.914 | 51.436 | 0.407 | 0.812 | 2.077 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | True | 85.996 | 67.542 | 0.361 | 0.497 | 0.297 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | False | 64.852 | 53.194 | 0.372 | 0.796 | 1.537 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | True | 66.634 | 55.796 | 0.388 | 0.675 | 1.477 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 64.411 | 56.676 | n/a | n/a | 2.528 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 62.990 | 54.727 | n/a | n/a | 2.968 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 62.558 | 45.661 | n/a | n/a | 2.423 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 59.980 | 32.831 | n/a | n/a | 3.450 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 64.265 | 51.663 | n/a | n/a | 1.981 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 64.866 | 53.639 | n/a | n/a | 2.220 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 65.800 | 56.417 | n/a | n/a | 2.521 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 67.407 | 58.378 | n/a | n/a | 2.612 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 66.337 | 61.161 | n/a | n/a | 2.818 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | True | True | 86.033 | 74.286 | 0.317 | 0.335 | 0.697 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | True | 64.910 | 52.688 | 0.435 | 0.668 | 0.900 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | True | True | 68.738 | 54.939 | 0.355 | 0.606 | 1.153 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 66.504 | 57.101 | n/a | n/a | 2.111 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 61.243 | 49.552 | n/a | n/a | 2.895 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 64.047 | 51.981 | n/a | n/a | 2.508 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 61.886 | 43.449 | 0.438 | 1.056 | 3.496 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 72.495 | 45.132 | 0.414 | 1.064 | 2.542 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 88.808 | 84.429 | 0.299 | 0.369 | 0.224 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | True | 61.675 | 44.510 | 0.480 | 0.747 | 0.803 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 57.801 | 47.065 | 0.509 | 0.683 | 0.441 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | False | False | 55.705 | 45.165 | n/a | n/a | 3.370 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 72.578 | 47.839 | 0.447 | 0.904 | 2.708 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 59.507 | 48.737 | 0.319 | 0.731 | 3.732 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 60.556 | 51.516 | 0.305 | 0.703 | 3.161 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 2.844 | 2.971 | 0.08183 | 5.497 | -0.06294 | 5.873 |
| vx_err_rms | 41 | 1.774 | 1.981 | 0.2966 | 3.45 | 0.2241 | 3.732 |
| pitch_abs_max | 41 | 0.5217 | 0.3032 | 0.1151 | 1.209 | 0.02718 | 1.215 |
| saturated_frac_worst_joint | 41 | 0.7009 | 0.9602 | 0 | 0.9869 | 0 | 0.9954 |
| energy_J | 41 | 6172 | 4229 | 870.9 | 1.299e+04 | 583.8 | 2.319e+04 |
| action_score_mean_0_100 | 41 | 66.53 | 64.31 | 57.8 | 86 | 55.7 | 88.81 |
| action_score_p10_0_100 | 41 | 55.36 | 54.73 | 44.51 | 74.29 | 32.83 | 84.43 |
| mean_vx_body_mps | 41 | 2.847 | 2.971 | 0.08182 | 5.5 | -0.06294 | 5.878 |
| max_sustained_forward_2s_mps | 41 | 3.798 | 3.814 | 0.5681 | 6.652 | 0.4949 | 7.404 |
| cot_abs | 28 | 2.378 | 0.7171 | 0.4024 | 6.267 | 0.3354 | 33.87 |
| cot_positive | 28 | 1.964 | 0.5752 | 0.362 | 4.118 | 0.3263 | 31.01 |
| cot_signed | 28 | 1.551 | 0.4105 | 0.3012 | 1.968 | 0.2712 | 28.14 |
| time_to_80pct_command_s | 39 | 2.676 | 3.046 | 0.2065 | 5.726 | 0.1465 | 6.283 |
| max_command_overspeed_mps | 41 | 0.8485 | 0.4303 | 0 | 2.076 | 0 | 11.06 |
