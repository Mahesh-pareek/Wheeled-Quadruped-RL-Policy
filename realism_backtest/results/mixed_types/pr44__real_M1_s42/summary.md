# Backtest: 20261130T191758Z

- Mode: **nominal**
- Started: 2026-11-30T19:17:58+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 13 / 41 completed (31.7%; 95% CI 19.6%–47.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 12/41 attempted (execution errors count as failures)
- Instrumented safety passes: 28/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 23778; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 69.942/100.
- Grades: GOOD 6167, WATCH 11276, POOR 6335.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 54.618 | 0.500 |
| Body stability | 89.450 | 0.250 |
| Action smoothness | 54.223 | 0.100 |
| Actuator headroom | 98.991 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 29.3% | 3.967 m/s | 2.056 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 19 |
| safety:tilt_over_70_deg | 13 |
| tracking_tolerance_exceeded | 28 |

| Safety failure reason | Cases |
|---|---:|
| tilt_over_70_deg | 13 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 60.771 | 47.388 | 4.364 | 9.639 | 1.070 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | True | False | 59.464 | 53.098 | 3.825 | 7.146 | 2.397 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 61.512 | 48.550 | 2.261 | 7.069 | 1.113 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | True | False | 60.374 | 50.137 | 3.830 | 10.589 | 2.032 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | True | False | 60.868 | 48.173 | 3.992 | 8.190 | 1.529 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | True | 88.229 | 68.760 | 0.430 | 0.502 | 0.582 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | True | 66.116 | 50.586 | 0.381 | 0.745 | 1.372 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 90.657 | 73.583 | 0.292 | 0.334 | 0.510 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | False | 64.653 | 50.391 | 0.270 | 0.573 | 1.816 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | True | 83.867 | 73.788 | 0.432 | 0.586 | 0.316 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | False | 76.938 | 65.645 | 0.487 | 0.732 | 0.378 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | False | 76.513 | 65.251 | 0.467 | 0.763 | 0.277 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | True | 89.370 | 74.870 | 0.434 | 0.491 | 0.595 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | True | 64.354 | 49.886 | 0.382 | 0.771 | 2.041 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | True | 89.854 | 70.357 | 0.406 | 0.482 | 0.374 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | True | 66.145 | 51.003 | 0.357 | 0.735 | 1.746 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | True | 67.266 | 50.082 | 0.349 | 0.645 | 1.467 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 58.491 | 30.988 | n/a | n/a | 3.322 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 62.355 | 49.497 | n/a | n/a | 2.860 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 65.004 | 50.700 | n/a | n/a | 2.495 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 66.402 | 50.532 | n/a | n/a | 2.563 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 66.844 | 51.126 | n/a | n/a | 2.314 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 66.650 | 50.425 | n/a | n/a | 2.342 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 66.741 | 49.486 | n/a | n/a | 2.487 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 64.465 | 48.640 | n/a | n/a | 2.531 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 62.994 | 47.310 | n/a | n/a | 2.532 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | True | True | 88.063 | 75.070 | 0.315 | 0.329 | 0.648 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | True | 90.917 | 79.147 | 0.356 | 0.365 | 0.801 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | False | False | 66.159 | 49.624 | n/a | n/a | 1.067 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 64.135 | 44.584 | n/a | n/a | 2.168 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 63.619 | 50.893 | n/a | n/a | 2.936 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 63.837 | 49.202 | n/a | n/a | 2.727 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 57.523 | 38.002 | 0.518 | 1.195 | 4.874 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 69.586 | 39.279 | 0.478 | 1.094 | 3.709 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 87.414 | 80.729 | 0.290 | 0.353 | 0.248 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | False | 61.576 | 45.427 | 0.443 | 0.699 | 0.880 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 65.996 | 52.716 | 0.378 | 0.480 | 0.541 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | True | False | 56.050 | 43.544 | 0.329 | 0.740 | 3.021 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 70.810 | 45.862 | 0.486 | 0.882 | 3.246 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 61.570 | 51.422 | 0.318 | 0.740 | 4.004 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 62.335 | 52.270 | 0.305 | 0.696 | 3.542 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 2.89 | 2.895 | 0.08157 | 5.199 | -0.02106 | 6.593 |
| vx_err_rms | 41 | 1.89 | 2.032 | 0.3159 | 3.709 | 0.2476 | 4.874 |
| pitch_abs_max | 41 | 0.4952 | 0.3778 | 0.08745 | 1.178 | 0.03136 | 1.195 |
| saturated_frac_worst_joint | 41 | 0.276 | 0.3797 | 0 | 0.5513 | 0 | 0.5539 |
| energy_J | 41 | 5884 | 3911 | 1880 | 1.56e+04 | 729.2 | 2.233e+04 |
| action_score_mean_0_100 | 41 | 69.18 | 66 | 58.49 | 89.85 | 56.05 | 90.92 |
| action_score_p10_0_100 | 41 | 54.1 | 50.42 | 39.28 | 75.07 | 30.99 | 80.73 |
| mean_vx_body_mps | 41 | 2.893 | 2.903 | 0.08191 | 5.202 | -0.02105 | 6.6 |
| max_sustained_forward_2s_mps | 41 | 3.967 | 4.315 | 0.6717 | 7.323 | 0.644 | 8.418 |
| cot_abs | 28 | 2.056 | 0.7335 | 0.3408 | 9.132 | 0.329 | 10.59 |
| cot_positive | 28 | 1.513 | 0.54 | 0.3214 | 6.683 | 0.3132 | 7.209 |
| cot_signed | 28 | 0.9704 | 0.418 | 0.2904 | 3.935 | 0.2704 | 4.364 |
| time_to_80pct_command_s | 37 | 2.5 | 2.886 | 0.3688 | 4.732 | 0.2725 | 5.564 |
| max_command_overspeed_mps | 41 | 0.8152 | 0.4109 | 0 | 1.698 | 0 | 10.12 |
