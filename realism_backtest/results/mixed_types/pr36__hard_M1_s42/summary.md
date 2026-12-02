# Backtest: 20261130T191758Z

- Mode: **nominal**
- Started: 2026-11-30T19:17:58+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 18 / 41 completed (43.9%; 95% CI 29.9%–59.0%)

- Commands outside deploy.yaml bounds: 1; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/41 attempted (execution errors count as failures)
- Instrumented safety passes: 18/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 18653; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 63.780/100.
- Grades: GOOD 2110, WATCH 9349, POOR 7194.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 49.829 | 0.500 |
| Body stability | 84.234 | 0.250 |
| Action smoothness | 33.720 | 0.100 |
| Actuator headroom | 96.235 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 2.4% | 3.915 m/s | 1.655 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 13 |
| safety:self_collision | 5 |
| safety:tilt_over_70_deg | 18 |
| tracking_tolerance_exceeded | 39 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 5 |
| tilt_over_70_deg | 18 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | False | False | 59.170 | 37.638 | n/a | n/a | 1.247 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | False | False | 67.360 | 60.524 | n/a | n/a | 1.301 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | False | False | 52.580 | 37.276 | n/a | n/a | 1.688 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | False | False | 73.853 | 64.675 | n/a | n/a | 0.918 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | True | False | 60.466 | 52.332 | 9.081 | 14.820 | 1.492 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | False | 76.419 | 66.829 | 0.481 | 0.729 | 0.477 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | False | 62.000 | 54.905 | 0.410 | 0.893 | 1.404 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | False | False | 69.546 | 55.160 | n/a | n/a | 0.650 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | False | 60.028 | 49.632 | 0.301 | 0.783 | 1.491 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | False | 77.873 | 67.803 | 0.458 | 0.769 | 0.310 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | False | False | 70.657 | 60.317 | n/a | n/a | 0.520 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | False | 72.431 | 63.397 | 0.608 | 1.185 | 0.433 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | False | 73.693 | 61.508 | 0.482 | 0.763 | 0.493 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | False | 61.996 | 54.464 | 0.402 | 0.945 | 1.435 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | False | False | 70.864 | 62.566 | n/a | n/a | 0.801 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | False | False | 62.634 | 55.237 | n/a | n/a | 1.642 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | False | False | 61.605 | 52.282 | n/a | n/a | 2.346 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 58.261 | 46.980 | n/a | n/a | 2.165 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 58.152 | 50.401 | n/a | n/a | 2.573 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 56.738 | 41.909 | n/a | n/a | 2.098 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 57.356 | 47.237 | n/a | n/a | 2.446 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 56.773 | 33.461 | n/a | n/a | 2.000 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 59.657 | 37.956 | n/a | n/a | 1.881 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 57.425 | 46.973 | n/a | n/a | 2.232 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 55.954 | 46.680 | n/a | n/a | 2.695 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 63.323 | 54.345 | n/a | n/a | 2.318 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | False | False | 55.914 | 49.010 | n/a | n/a | 1.798 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | False | 62.490 | 48.995 | 0.581 | 1.254 | 1.021 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | False | False | 47.960 | 36.545 | n/a | n/a | 1.160 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 52.718 | 40.849 | n/a | n/a | 1.996 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 54.356 | 43.438 | n/a | n/a | 2.476 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 57.111 | 33.704 | n/a | n/a | 2.521 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 60.368 | 42.353 | 0.458 | 1.127 | 3.576 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 71.813 | 52.112 | 0.445 | 1.100 | 2.705 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 84.075 | 76.385 | 0.277 | 0.450 | 0.288 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | False | 55.223 | 44.807 | 0.464 | 0.814 | 0.951 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 58.543 | 47.913 | 0.477 | 0.700 | 0.453 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | True | False | 59.221 | 50.435 | 0.350 | 0.869 | 2.789 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 67.193 | 43.726 | 0.482 | 1.119 | 2.601 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 64.376 | 57.505 | 0.305 | 0.726 | 3.102 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 61.172 | 53.369 | 0.317 | 0.743 | 3.063 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 3.134 | 3.084 | 0.08093 | 5.611 | -0.3105 | 6.394 |
| vx_err_rms | 41 | 1.696 | 1.688 | 0.4328 | 3.063 | 0.2881 | 3.576 |
| pitch_abs_max | 41 | 0.5408 | 0.4177 | 0.1164 | 1.185 | 0.109 | 1.198 |
| saturated_frac_worst_joint | 41 | 0.6929 | 0.9957 | 0.01536 | 0.9993 | 0 | 0.9995 |
| energy_J | 41 | 7360 | 5388 | 636.9 | 1.723e+04 | 329.3 | 2.682e+04 |
| action_score_mean_0_100 | 41 | 62.67 | 60.47 | 52.72 | 76.42 | 47.96 | 84.07 |
| action_score_p10_0_100 | 41 | 50.82 | 50.4 | 36.55 | 66.83 | 33.46 | 76.39 |
| mean_vx_body_mps | 41 | 3.14 | 3.086 | 0.08089 | 5.616 | -0.3126 | 6.401 |
| max_sustained_forward_2s_mps | 41 | 3.915 | 4.235 | 0 | 6.813 | 0 | 7.512 |
| cot_abs | 18 | 1.655 | 0.8414 | 0.6628 | 3.289 | 0.4505 | 14.82 |
| cot_positive | 18 | 1.282 | 0.6307 | 0.4926 | 2.573 | 0.3638 | 11.95 |
| cot_signed | 18 | 0.91 | 0.4578 | 0.2978 | 1.879 | 0.2771 | 9.081 |
| time_to_80pct_command_s | 37 | 1.819 | 1.428 | 0.3454 | 4.564 | 0.1925 | 5.062 |
| max_command_overspeed_mps | 41 | 0.7696 | 0.4645 | 0 | 1.487 | 0 | 6.18 |
