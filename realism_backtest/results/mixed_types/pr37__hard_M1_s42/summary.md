# Backtest: 20261130T191658Z

- Mode: **nominal**
- Started: 2026-11-30T19:16:58+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 12 / 41 completed (29.3%; 95% CI 17.6%–44.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 8/41 attempted (execution errors count as failures)
- Instrumented safety passes: 28/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 23571; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 64.344/100.
- Grades: GOOD 3417, WATCH 10945, POOR 9209.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 47.055 | 0.500 |
| Body stability | 86.035 | 0.250 |
| Action smoothness | 46.720 | 0.100 |
| Actuator headroom | 97.574 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 19.5% | 3.837 m/s | 1.984 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 20 |
| safety:self_collision | 1 |
| safety:tilt_over_70_deg | 12 |
| tracking_tolerance_exceeded | 33 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |
| tilt_over_70_deg | 12 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 63.034 | 56.050 | 2.248 | 5.307 | 0.979 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | True | False | 55.937 | 52.328 | 17.664 | 22.914 | 2.434 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 63.052 | 61.060 | 0.769 | 2.215 | 0.965 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | True | False | 62.236 | 56.390 | 1.778 | 5.338 | 1.976 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | True | False | 60.406 | 51.430 | 1.656 | 3.191 | 1.084 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | True | 64.901 | 52.488 | 0.489 | 0.720 | 0.602 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | False | 56.276 | 44.832 | 0.461 | 0.871 | 1.282 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 69.113 | 62.307 | 0.347 | 0.435 | 0.527 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | False | False | 57.107 | 43.232 | n/a | n/a | 2.101 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | False | 76.829 | 65.429 | 0.321 | 0.523 | 0.329 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | False | 74.425 | 59.216 | 0.351 | 0.704 | 0.459 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | False | 76.885 | 67.251 | 0.432 | 0.711 | 0.271 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | True | 65.028 | 51.926 | 0.494 | 0.730 | 0.628 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | False | 56.420 | 45.009 | 0.455 | 0.860 | 2.012 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | True | 85.749 | 71.339 | 0.338 | 0.448 | 0.278 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | False | 56.920 | 45.778 | 0.446 | 0.859 | 1.952 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | False | 55.346 | 43.641 | 0.405 | 0.761 | 1.422 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 57.254 | 34.591 | n/a | n/a | 2.726 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 65.870 | 51.044 | n/a | n/a | 3.117 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 57.663 | 45.074 | n/a | n/a | 2.218 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 54.254 | 31.765 | n/a | n/a | 6.061 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 59.088 | 44.277 | n/a | n/a | 1.980 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 58.873 | 34.530 | n/a | n/a | 2.470 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 62.693 | 49.339 | n/a | n/a | 2.398 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 64.587 | 52.269 | n/a | n/a | 2.564 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 61.230 | 49.927 | n/a | n/a | 2.581 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | True | True | 85.203 | 72.515 | 0.318 | 0.343 | 0.703 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | True | 69.394 | 57.009 | 0.411 | 0.605 | 0.913 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | True | False | 60.605 | 49.067 | 0.383 | 0.656 | 1.099 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 56.356 | 40.894 | n/a | n/a | 1.916 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 54.947 | 36.786 | n/a | n/a | 2.991 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 54.044 | 31.842 | n/a | n/a | 4.502 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 60.884 | 40.678 | 0.439 | 1.127 | 3.627 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 71.323 | 43.141 | 0.434 | 1.117 | 2.700 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 89.548 | 80.333 | 0.288 | 0.396 | 0.218 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | False | 57.478 | 42.293 | 0.477 | 0.798 | 0.756 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | True | 59.533 | 43.888 | 0.491 | 0.747 | 0.528 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | True | False | 56.660 | 45.160 | 0.365 | 0.863 | 3.519 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 69.752 | 42.826 | 0.466 | 0.898 | 2.576 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 58.716 | 47.886 | 0.323 | 0.718 | 3.777 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 58.897 | 49.306 | 0.310 | 0.704 | 3.192 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 2.826 | 3.015 | 0.0821 | 5.117 | -0.04549 | 5.826 |
| vx_err_rms | 41 | 1.913 | 1.976 | 0.2782 | 3.777 | 0.218 | 6.061 |
| pitch_abs_max | 41 | 0.4944 | 0.2675 | 0.1348 | 1.145 | 0.02459 | 1.221 |
| saturated_frac_worst_joint | 41 | 0.6869 | 0.9267 | 0.002857 | 0.9942 | 0 | 0.9964 |
| energy_J | 41 | 6408 | 4823 | 1386 | 1.419e+04 | 569 | 2.298e+04 |
| action_score_mean_0_100 | 41 | 63.52 | 60.61 | 54.95 | 85.2 | 54.04 | 89.55 |
| action_score_p10_0_100 | 41 | 49.91 | 49.07 | 34.53 | 71.34 | 31.76 | 80.33 |
| mean_vx_body_mps | 41 | 2.83 | 3.027 | 0.08216 | 5.122 | -0.04548 | 5.853 |
| max_sustained_forward_2s_mps | 41 | 3.837 | 3.869 | 0.5912 | 5.787 | 0.5284 | 13.6 |
| cot_abs | 28 | 1.984 | 0.7539 | 0.4094 | 5.328 | 0.3433 | 22.91 |
| cot_positive | 28 | 1.588 | 0.6129 | 0.3591 | 3.701 | 0.3307 | 20.29 |
| cot_signed | 28 | 1.191 | 0.4364 | 0.3127 | 2.083 | 0.2881 | 17.66 |
| time_to_80pct_command_s | 36 | 2.101 | 2.374 | 0.1943 | 5.059 | 0.146 | 6.847 |
| max_command_overspeed_mps | 41 | 0.8418 | 0.1882 | 0 | 1.177 | 0 | 20.06 |
