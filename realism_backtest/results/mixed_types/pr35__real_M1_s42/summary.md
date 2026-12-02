# Backtest: 20261130T191658Z

- Mode: **nominal**
- Started: 2026-11-30T19:16:58+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 13 / 41 completed (31.7%; 95% CI 19.6%–47.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 5/41 attempted (execution errors count as failures)
- Instrumented safety passes: 26/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 22520; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 63.008/100.
- Grades: GOOD 1922, WATCH 11740, POOR 8858.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 46.846 | 0.500 |
| Body stability | 87.378 | 0.250 |
| Action smoothness | 31.696 | 0.100 |
| Actuator headroom | 97.140 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 12.2% | 4.237 m/s | 1.951 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 11 |
| safety:self_collision | 2 |
| safety:tilt_over_70_deg | 13 |
| tracking_tolerance_exceeded | 36 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |
| tilt_over_70_deg | 13 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 65.114 | 55.324 | 2.136 | 4.395 | 0.953 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | False | False | 57.651 | 42.032 | n/a | n/a | 2.223 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 61.007 | 49.584 | 3.262 | 11.706 | 1.040 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | True | False | 58.068 | 49.241 | 5.071 | 17.136 | 2.007 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | False | False | 61.722 | 53.438 | n/a | n/a | 0.961 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | True | 73.525 | 68.104 | 0.243 | 0.573 | 0.485 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | False | 70.102 | 59.082 | 0.248 | 0.752 | 1.137 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 74.973 | 66.941 | 0.168 | 0.448 | 0.509 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | False | 66.100 | 53.575 | 0.210 | 0.644 | 1.499 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | False | 67.244 | 57.780 | 0.283 | 0.589 | 0.694 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | False | 67.029 | 55.755 | 0.339 | 0.738 | 0.519 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | False | 71.746 | 60.047 | 0.383 | 0.751 | 0.229 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | True | 74.171 | 67.846 | 0.237 | 0.572 | 0.510 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | False | 62.278 | 51.896 | 0.250 | 0.804 | 1.691 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | False | 67.678 | 59.124 | 0.290 | 0.606 | 0.623 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | False | 62.346 | 52.058 | 0.237 | 0.766 | 1.437 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | False | 68.850 | 59.586 | 0.228 | 0.674 | 1.194 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 57.820 | 48.289 | n/a | n/a | 2.183 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 59.815 | 47.923 | n/a | n/a | 2.367 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 57.562 | 49.919 | n/a | n/a | 2.155 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 57.588 | 48.825 | n/a | n/a | 2.413 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 59.113 | 50.805 | n/a | n/a | 1.966 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 55.590 | 45.070 | n/a | n/a | 1.995 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 56.396 | 46.990 | n/a | n/a | 2.236 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 59.009 | 53.800 | n/a | n/a | 2.413 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 57.919 | 50.410 | n/a | n/a | 2.164 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | True | False | 61.213 | 52.600 | 0.361 | 0.858 | 0.808 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | True | 74.936 | 68.569 | 0.214 | 0.571 | 0.855 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | False | False | 66.648 | 61.085 | n/a | n/a | 1.096 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 57.410 | 49.856 | n/a | n/a | 1.934 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 56.987 | 45.390 | n/a | n/a | 2.492 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 53.804 | 43.424 | n/a | n/a | 2.346 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 49.462 | 36.935 | 0.496 | 1.538 | 4.834 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 62.960 | 39.106 | 0.439 | 1.225 | 3.471 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 89.273 | 77.862 | 0.251 | 0.310 | 0.250 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | False | 63.074 | 49.942 | 0.244 | 0.684 | 0.745 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 62.302 | 50.496 | 0.240 | 0.597 | 0.473 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | True | False | 51.502 | 38.397 | 0.321 | 0.996 | 2.895 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 62.947 | 41.262 | 0.326 | 1.097 | 3.272 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 45.783 | 35.826 | 0.264 | 0.812 | 2.253 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 45.134 | 35.427 | 0.290 | 0.889 | 2.174 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 3.292 | 3.234 | 0.07256 | 6.408 | -0.08193 | 7.236 |
| vx_err_rms | 41 | 1.646 | 1.691 | 0.4725 | 3.272 | 0.2292 | 4.834 |
| pitch_abs_max | 41 | 0.3852 | 0.2547 | 0.1118 | 0.7994 | 0.08241 | 1.08 |
| saturated_frac_worst_joint | 41 | 0.1798 | 0.1918 | 0.02214 | 0.5771 | 0 | 0.6525 |
| energy_J | 41 | 7648 | 4711 | 1290 | 2.119e+04 | 555.1 | 3.88e+04 |
| action_score_mean_0_100 | 41 | 62.29 | 61.72 | 49.46 | 74.94 | 45.13 | 89.27 |
| action_score_p10_0_100 | 41 | 51.94 | 50.5 | 36.93 | 68.1 | 35.43 | 77.86 |
| mean_vx_body_mps | 41 | 3.297 | 3.234 | 0.07304 | 6.412 | -0.08192 | 7.241 |
| max_sustained_forward_2s_mps | 41 | 4.237 | 4.518 | 0.6105 | 8.411 | 0 | 8.578 |
| cot_abs | 26 | 1.951 | 0.7511 | 0.479 | 9.878 | 0.3098 | 17.14 |
| cot_positive | 26 | 1.303 | 0.5143 | 0.3293 | 6.43 | 0.2805 | 11.1 |
| cot_signed | 26 | 0.6551 | 0.2736 | 0.2108 | 2.981 | 0.1681 | 5.071 |
| time_to_80pct_command_s | 40 | 1.898 | 2.032 | 0.3084 | 4.208 | 0.224 | 5.063 |
| max_command_overspeed_mps | 41 | 0.8494 | 0.4497 | 0 | 2.281 | 0 | 2.658 |
