# Backtest: 20261130T191737Z

- Mode: **nominal**
- Started: 2026-11-30T19:17:38+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 10 / 41 completed (24.4%; 95% CI 13.8%–39.3%)

- Commands outside deploy.yaml bounds: 5; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 10/41 attempted (execution errors count as failures)
- Instrumented safety passes: 29/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 24166; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 65.323/100.
- Grades: GOOD 3422, WATCH 12494, POOR 8250.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 48.675 | 0.500 |
| Body stability | 86.870 | 0.250 |
| Action smoothness | 46.358 | 0.100 |
| Actuator headroom | 97.549 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 24.4% | 3.939 m/s | 2.345 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 20 |
| safety:self_collision | 2 |
| safety:tilt_over_70_deg | 10 |
| tracking_tolerance_exceeded | 31 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |
| tilt_over_70_deg | 10 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 63.034 | 56.050 | 2.248 | 5.307 | 0.979 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | True | False | 56.521 | 54.505 | 28.994 | 35.224 | 2.444 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 63.052 | 61.060 | 0.769 | 2.215 | 0.965 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | True | False | 62.236 | 56.390 | 1.778 | 5.338 | 1.976 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | True | False | 60.406 | 51.430 | 1.656 | 3.191 | 1.084 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | True | 64.670 | 53.603 | 0.515 | 0.780 | 0.482 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | False | 65.133 | 53.887 | 0.390 | 0.823 | 1.344 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 59.583 | 52.992 | 0.364 | 0.468 | 0.529 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | False | 62.213 | 49.592 | 0.269 | 0.671 | 1.627 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | False | 76.829 | 65.429 | 0.321 | 0.523 | 0.329 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | False | 74.425 | 59.216 | 0.351 | 0.704 | 0.459 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | False | 76.885 | 67.251 | 0.432 | 0.711 | 0.271 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | True | 64.554 | 53.702 | 0.521 | 0.775 | 0.530 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | False | 60.437 | 49.964 | 0.405 | 0.848 | 1.884 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | True | 85.749 | 71.339 | 0.338 | 0.448 | 0.278 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | False | False | 63.971 | 52.587 | n/a | n/a | 1.985 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | True | 64.595 | 55.080 | 0.383 | 0.674 | 1.470 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 61.524 | 34.954 | n/a | n/a | 2.714 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 62.262 | 53.300 | n/a | n/a | 2.983 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 58.599 | 37.266 | n/a | n/a | 4.496 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | True | False | 47.363 | 34.967 | 0.236 | 0.446 | 3.492 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 59.977 | 31.960 | n/a | n/a | 2.232 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 63.061 | 50.483 | n/a | n/a | 2.151 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 61.818 | 37.548 | n/a | n/a | 2.451 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 67.100 | 58.030 | n/a | n/a | 2.663 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 65.103 | 59.632 | n/a | n/a | 2.836 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | True | True | 85.203 | 72.515 | 0.318 | 0.343 | 0.703 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | True | 65.646 | 52.986 | 0.436 | 0.687 | 0.911 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | True | True | 70.162 | 59.116 | 0.355 | 0.619 | 1.149 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 64.799 | 50.420 | n/a | n/a | 2.086 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 61.789 | 51.741 | n/a | n/a | 2.981 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 64.197 | 55.402 | n/a | n/a | 2.621 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 62.699 | 45.018 | 0.430 | 1.045 | 3.526 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 71.582 | 45.774 | 0.435 | 1.116 | 2.688 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 88.033 | 80.544 | 0.304 | 0.388 | 0.230 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | True | 61.506 | 45.376 | 0.470 | 0.748 | 0.802 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 58.184 | 46.251 | 0.510 | 0.687 | 0.450 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | True | False | 56.660 | 45.160 | 0.365 | 0.863 | 3.519 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 71.698 | 46.665 | 0.459 | 0.943 | 2.729 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 58.716 | 47.886 | 0.323 | 0.718 | 3.777 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 58.897 | 49.306 | 0.310 | 0.704 | 3.192 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 2.878 | 2.982 | 0.08138 | 5.117 | -0.06102 | 6.1 |
| vx_err_rms | 41 | 1.854 | 1.976 | 0.2782 | 3.526 | 0.23 | 4.496 |
| pitch_abs_max | 41 | 0.4602 | 0.2675 | 0.1348 | 1.195 | 0.02459 | 1.214 |
| saturated_frac_worst_joint | 41 | 0.6977 | 0.9494 | 0.002857 | 0.985 | 0 | 0.995 |
| energy_J | 41 | 6569 | 4837 | 1386 | 1.419e+04 | 569 | 2.298e+04 |
| action_score_mean_0_100 | 41 | 65.14 | 63.05 | 56.66 | 85.2 | 47.36 | 88.03 |
| action_score_p10_0_100 | 41 | 52.59 | 52.99 | 34.97 | 71.34 | 31.96 | 80.54 |
| mean_vx_body_mps | 41 | 2.881 | 2.984 | 0.08136 | 5.122 | -0.06101 | 6.106 |
| max_sustained_forward_2s_mps | 41 | 3.939 | 4.052 | 0.5429 | 5.966 | 0.5284 | 11.48 |
| cot_abs | 29 | 2.345 | 0.7182 | 0.4113 | 5.326 | 0.3433 | 35.22 |
| cot_positive | 29 | 1.943 | 0.5984 | 0.3432 | 3.69 | 0.3307 | 32.11 |
| cot_signed | 29 | 1.541 | 0.4046 | 0.2831 | 2.06 | 0.2364 | 28.99 |
| time_to_80pct_command_s | 36 | 2.529 | 2.676 | 0.1943 | 5.984 | 0.146 | 6.594 |
| max_command_overspeed_mps | 41 | 1.197 | 0.4959 | 0 | 5.008 | 0 | 14.21 |
