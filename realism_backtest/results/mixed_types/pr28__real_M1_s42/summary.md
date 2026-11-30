# Backtest: 20261130T191737Z

- Mode: **nominal**
- Started: 2026-11-30T19:17:38+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 16 / 41 completed (39.0%; 95% CI 25.7%–54.3%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 10/41 attempted (execution errors count as failures)
- Instrumented safety passes: 22/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 21236; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 63.929/100.
- Grades: GOOD 2069, WATCH 10648, POOR 8519.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 47.249 | 0.500 |
| Body stability | 83.916 | 0.250 |
| Action smoothness | 44.633 | 0.100 |
| Actuator headroom | 99.082 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 24.4% | 3.811 m/s | 2.765 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 17 |
| safety:self_collision | 3 |
| safety:tilt_over_70_deg | 16 |
| tracking_tolerance_exceeded | 31 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 3 |
| tilt_over_70_deg | 16 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 64.985 | 56.720 | 1.832 | 4.443 | 0.958 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | True | False | 56.986 | 51.895 | 20.623 | 29.636 | 2.448 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 62.093 | 48.575 | 2.451 | 9.863 | 1.049 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | False | False | 51.750 | 41.317 | n/a | n/a | 2.004 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | True | False | 62.135 | 52.064 | 0.744 | 1.530 | 0.862 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | True | 67.621 | 56.583 | 0.481 | 0.732 | 0.686 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | True | 63.090 | 50.364 | 0.412 | 0.728 | 1.195 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 76.006 | 63.082 | 0.355 | 0.484 | 0.569 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | True | 54.145 | 41.002 | 0.290 | 0.569 | 1.627 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | True | 69.740 | 58.767 | 0.564 | 0.979 | 0.475 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | True | 69.742 | 57.427 | 0.636 | 1.111 | 0.388 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | True | 66.238 | 54.446 | 0.692 | 1.514 | 0.339 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | True | 67.787 | 56.272 | 0.478 | 0.718 | 0.669 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | False | 55.948 | 43.543 | 0.385 | 0.737 | 1.705 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | True | 68.535 | 58.350 | 0.511 | 0.920 | 0.568 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | False | 56.113 | 44.085 | 0.367 | 0.712 | 1.460 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | False | 62.095 | 49.781 | 0.356 | 0.650 | 1.226 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 62.017 | 52.696 | n/a | n/a | 2.486 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 66.090 | 54.047 | n/a | n/a | 3.007 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 61.102 | 50.351 | n/a | n/a | 2.313 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 61.320 | 49.474 | n/a | n/a | 2.442 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 61.601 | 48.670 | n/a | n/a | 1.904 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 61.770 | 49.040 | n/a | n/a | 2.037 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 61.378 | 50.800 | n/a | n/a | 2.333 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 62.610 | 52.369 | n/a | n/a | 2.474 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 65.915 | 54.557 | n/a | n/a | 2.617 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | False | False | 62.727 | 55.775 | n/a | n/a | 0.829 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | False | False | 70.769 | 68.078 | n/a | n/a | 0.939 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | False | False | 58.062 | 48.325 | n/a | n/a | 1.297 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 59.489 | 48.652 | n/a | n/a | 1.869 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 59.292 | 47.742 | n/a | n/a | 2.976 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 59.252 | 48.828 | n/a | n/a | 2.354 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 64.483 | 48.219 | 0.377 | 1.236 | 3.592 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 73.434 | 48.044 | 0.386 | 1.277 | 2.916 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 88.579 | 81.227 | 0.215 | 0.338 | 0.214 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | False | 55.835 | 40.000 | 0.485 | 0.832 | 0.720 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 58.209 | 42.407 | 0.509 | 0.719 | 0.516 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | False | False | 61.702 | 53.443 | n/a | n/a | 4.875 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 69.976 | 44.231 | 0.307 | 1.098 | 2.598 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | False | False | 61.290 | 53.710 | n/a | n/a | 4.234 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | False | False | 60.190 | 52.458 | n/a | n/a | 4.195 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 2.907 | 3.075 | 0.07845 | 4.925 | -0.1424 | 6.12 |
| vx_err_rms | 41 | 1.804 | 1.705 | 0.3876 | 4.195 | 0.2138 | 4.875 |
| pitch_abs_max | 41 | 0.5992 | 0.3698 | 0.1458 | 1.197 | 0.0844 | 1.214 |
| saturated_frac_worst_joint | 41 | 0.3498 | 0.4459 | 0.008929 | 0.529 | 0 | 0.5675 |
| energy_J | 41 | 6369 | 6218 | 2453 | 1.163e+04 | 678.2 | 1.513e+04 |
| action_score_mean_0_100 | 41 | 63.47 | 62.09 | 55.84 | 73.43 | 51.75 | 88.58 |
| action_score_p10_0_100 | 41 | 51.89 | 50.8 | 41.32 | 63.08 | 40 | 81.23 |
| mean_vx_body_mps | 41 | 2.91 | 3.081 | 0.07824 | 4.929 | -0.1424 | 6.125 |
| max_sustained_forward_2s_mps | 41 | 3.811 | 3.664 | 0.6176 | 6.184 | 0.5957 | 7.198 |
| cot_abs | 22 | 2.765 | 0.8755 | 0.4886 | 9.592 | 0.3376 | 29.64 |
| cot_positive | 22 | 2.143 | 0.6806 | 0.4202 | 6.006 | 0.2765 | 25.13 |
| cot_signed | 22 | 1.521 | 0.4796 | 0.2907 | 2.42 | 0.2155 | 20.62 |
| time_to_80pct_command_s | 36 | 2.223 | 2.154 | 0.1865 | 5.741 | 0.155 | 6.917 |
| max_command_overspeed_mps | 41 | 0.5714 | 0.4286 | 0 | 1.776 | 0 | 2.142 |
