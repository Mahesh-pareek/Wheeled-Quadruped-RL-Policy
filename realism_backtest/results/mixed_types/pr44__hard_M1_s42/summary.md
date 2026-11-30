# Backtest: 20261130T191818Z

- Mode: **nominal**
- Started: 2026-11-30T19:18:18+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 13 / 41 completed (31.7%; 95% CI 19.6%–47.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 5/41 attempted (execution errors count as failures)
- Instrumented safety passes: 28/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 23680; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 68.671/100.
- Grades: GOOD 5652, WATCH 11072, POOR 6956.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 52.975 | 0.500 |
| Body stability | 88.548 | 0.250 |
| Action smoothness | 52.083 | 0.100 |
| Actuator headroom | 98.919 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 12.2% | 3.947 m/s | 2.040 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 17 |
| safety:tilt_over_70_deg | 13 |
| tracking_tolerance_exceeded | 35 |

| Safety failure reason | Cases |
|---|---:|
| tilt_over_70_deg | 13 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 61.151 | 45.562 | 3.384 | 8.210 | 1.091 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | True | False | 59.551 | 46.099 | 4.846 | 11.534 | 2.509 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 60.972 | 46.890 | 2.046 | 6.631 | 1.110 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | True | False | 58.494 | 47.728 | 2.490 | 8.322 | 1.968 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | True | False | 60.434 | 49.981 | 3.725 | 7.183 | 1.481 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | False | 87.415 | 67.220 | 0.427 | 0.512 | 0.580 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | False | 62.946 | 50.797 | 0.374 | 0.752 | 1.362 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 89.783 | 74.441 | 0.288 | 0.341 | 0.499 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | False | 60.093 | 47.037 | 0.271 | 0.601 | 1.822 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | False | 81.095 | 69.198 | 0.432 | 0.599 | 0.314 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | False | 75.601 | 64.368 | 0.475 | 0.777 | 0.369 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | False | 75.142 | 64.391 | 0.486 | 0.807 | 0.296 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | False | 87.206 | 69.859 | 0.416 | 0.503 | 0.579 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | False | 61.879 | 50.204 | 0.374 | 0.777 | 1.907 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | True | 88.742 | 68.563 | 0.397 | 0.491 | 0.373 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | False | 63.169 | 51.663 | 0.355 | 0.744 | 1.715 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | False | 63.436 | 49.805 | 0.336 | 0.667 | 1.485 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 63.852 | 51.332 | n/a | n/a | 2.555 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 61.217 | 50.382 | n/a | n/a | 2.861 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 64.500 | 51.686 | n/a | n/a | 2.467 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 63.944 | 48.404 | n/a | n/a | 2.571 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 64.388 | 47.898 | n/a | n/a | 2.282 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 62.103 | 34.240 | n/a | n/a | 2.245 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 65.208 | 50.442 | n/a | n/a | 2.520 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 65.039 | 50.823 | n/a | n/a | 2.580 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 57.641 | 30.279 | n/a | n/a | 2.719 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | True | True | 89.388 | 75.090 | 0.314 | 0.330 | 0.649 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | True | 90.770 | 78.812 | 0.357 | 0.367 | 0.803 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | False | False | 65.007 | 48.982 | n/a | n/a | 1.134 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 62.474 | 47.351 | n/a | n/a | 2.149 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 63.522 | 50.828 | n/a | n/a | 2.882 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 61.948 | 42.837 | n/a | n/a | 2.621 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 57.106 | 37.916 | 0.519 | 1.162 | 4.644 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 68.807 | 39.370 | 0.470 | 1.102 | 3.560 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 86.983 | 77.162 | 0.295 | 0.370 | 0.254 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | False | 60.952 | 44.671 | 0.442 | 0.709 | 0.869 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 63.792 | 51.059 | 0.339 | 0.510 | 0.527 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | True | False | 57.644 | 45.489 | 0.312 | 0.710 | 3.367 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 68.105 | 40.685 | 0.474 | 0.955 | 3.276 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 62.100 | 53.973 | 0.326 | 0.746 | 3.955 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 58.979 | 50.040 | 0.304 | 0.719 | 3.394 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 2.898 | 2.848 | 0.08974 | 5.352 | -0.02048 | 5.884 |
| vx_err_rms | 41 | 1.862 | 1.907 | 0.3143 | 3.56 | 0.2536 | 4.644 |
| pitch_abs_max | 41 | 0.4916 | 0.2895 | 0.08267 | 1.193 | 0.03474 | 1.206 |
| saturated_frac_worst_joint | 41 | 0.2767 | 0.3778 | 0 | 0.5582 | 0 | 0.5796 |
| energy_J | 41 | 6076 | 4222 | 1894 | 1.323e+04 | 761.8 | 2.305e+04 |
| action_score_mean_0_100 | 41 | 67.87 | 63.52 | 57.64 | 89.39 | 57.11 | 90.77 |
| action_score_p10_0_100 | 41 | 52.77 | 50.2 | 37.92 | 75.09 | 30.28 | 78.81 |
| mean_vx_body_mps | 41 | 2.902 | 2.852 | 0.08974 | 5.356 | -0.02046 | 5.89 |
| max_sustained_forward_2s_mps | 41 | 3.947 | 4.085 | 0.6157 | 7.014 | 0.5884 | 8.374 |
| cot_abs | 28 | 2.04 | 0.7318 | 0.3502 | 8.283 | 0.3302 | 11.53 |
| cot_positive | 28 | 1.471 | 0.5428 | 0.3258 | 5.677 | 0.3146 | 8.19 |
| cot_signed | 28 | 0.9025 | 0.4065 | 0.2902 | 3.606 | 0.2705 | 4.846 |
| time_to_80pct_command_s | 38 | 2.536 | 2.761 | 0.3564 | 4.873 | 0.2705 | 6.909 |
| max_command_overspeed_mps | 41 | 0.8106 | 0.3356 | 0 | 2.834 | 0 | 7.086 |
