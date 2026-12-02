# Backtest: 20261130T191717Z

- Mode: **nominal**
- Started: 2026-11-30T19:17:17+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 12 / 41 completed (29.3%; 95% CI 17.6%–44.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 6/41 attempted (execution errors count as failures)
- Instrumented safety passes: 25/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 22701; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 63.954/100.
- Grades: GOOD 2189, WATCH 12354, POOR 8158.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 48.435 | 0.500 |
| Body stability | 86.833 | 0.250 |
| Action smoothness | 33.627 | 0.100 |
| Actuator headroom | 97.773 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 14.6% | 4.322 m/s | 1.464 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 11 |
| safety:self_collision | 4 |
| safety:tilt_over_70_deg | 12 |
| tracking_tolerance_exceeded | 35 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 4 |
| tilt_over_70_deg | 12 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 64.530 | 57.228 | 2.197 | 4.496 | 0.940 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | True | False | 60.701 | 57.847 | 3.812 | 7.450 | 2.446 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 62.295 | 51.541 | 2.460 | 7.520 | 1.000 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | False | False | 57.777 | 45.908 | n/a | n/a | 1.863 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | False | False | 59.885 | 50.134 | n/a | n/a | 1.003 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | True | 74.897 | 67.884 | 0.233 | 0.599 | 0.503 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | False | 71.796 | 59.949 | 0.250 | 0.790 | 1.142 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 75.190 | 64.754 | 0.162 | 0.471 | 0.553 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | False | 68.651 | 56.023 | 0.207 | 0.640 | 1.586 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | False | 60.908 | 55.282 | 0.274 | 0.654 | 1.002 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | False | 62.349 | 55.185 | 0.304 | 0.741 | 0.878 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | False | 68.942 | 57.324 | 0.363 | 0.836 | 0.390 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | True | 74.143 | 64.933 | 0.235 | 0.618 | 0.527 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | False | 64.790 | 54.500 | 0.247 | 0.850 | 1.613 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | False | 59.536 | 55.142 | 0.272 | 0.664 | 1.040 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | True | 69.328 | 58.890 | 0.237 | 0.816 | 1.494 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | False | 71.990 | 59.962 | 0.233 | 0.696 | 1.184 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 57.769 | 48.119 | n/a | n/a | 2.185 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 54.973 | 35.989 | n/a | n/a | 2.988 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 56.930 | 41.360 | n/a | n/a | 2.143 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 58.601 | 51.336 | n/a | n/a | 2.417 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 59.927 | 50.427 | n/a | n/a | 2.002 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 55.317 | 46.058 | n/a | n/a | 2.015 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 55.185 | 44.300 | n/a | n/a | 2.313 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 59.438 | 34.345 | n/a | n/a | 2.527 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 51.840 | 31.765 | n/a | n/a | 2.643 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | True | False | 62.457 | 54.047 | 0.357 | 1.027 | 0.764 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | True | 75.659 | 68.341 | 0.204 | 0.611 | 0.864 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | False | False | 67.697 | 61.460 | n/a | n/a | 1.380 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 58.389 | 52.675 | n/a | n/a | 1.962 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 55.712 | 46.496 | n/a | n/a | 2.464 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 54.931 | 46.660 | n/a | n/a | 2.390 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 53.908 | 37.510 | 0.479 | 1.323 | 4.690 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 63.536 | 39.363 | 0.430 | 1.267 | 3.497 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 88.442 | 76.977 | 0.253 | 0.320 | 0.257 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | False | 62.287 | 50.493 | 0.253 | 0.724 | 0.781 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 61.094 | 48.681 | 0.237 | 0.628 | 0.505 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | False | False | 55.739 | 39.012 | n/a | n/a | 3.806 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 63.142 | 40.668 | 0.327 | 1.145 | 3.342 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 56.669 | 43.467 | 0.295 | 0.825 | 3.341 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 52.915 | 39.056 | 0.298 | 0.881 | 3.023 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 3.26 | 3.492 | 0.08592 | 5.414 | -0.08376 | 6.255 |
| vx_err_rms | 41 | 1.792 | 1.613 | 0.5034 | 3.497 | 0.2571 | 4.69 |
| pitch_abs_max | 41 | 0.4502 | 0.3332 | 0.1139 | 1.035 | 0.08179 | 1.133 |
| saturated_frac_worst_joint | 41 | 0.1675 | 0.1656 | 0.01357 | 0.5273 | 0 | 0.581 |
| energy_J | 41 | 7179 | 5265 | 1669 | 1.389e+04 | 578.3 | 3.169e+04 |
| action_score_mean_0_100 | 41 | 62.69 | 60.91 | 53.91 | 75.19 | 51.84 | 88.44 |
| action_score_p10_0_100 | 41 | 51.25 | 51.34 | 35.99 | 67.88 | 31.77 | 76.98 |
| mean_vx_body_mps | 41 | 3.265 | 3.504 | 0.08601 | 5.418 | -0.08377 | 6.261 |
| max_sustained_forward_2s_mps | 41 | 4.322 | 4.888 | 0.5882 | 7.079 | 0.5385 | 8.209 |
| cot_abs | 25 | 1.464 | 0.7898 | 0.4965 | 6.859 | 0.3203 | 7.52 |
| cot_positive | 25 | 1.024 | 0.5225 | 0.3346 | 4.662 | 0.2865 | 5.631 |
| cot_signed | 25 | 0.5847 | 0.2723 | 0.2045 | 2.408 | 0.1618 | 3.812 |
| time_to_80pct_command_s | 39 | 1.919 | 2.057 | 0.2833 | 3.787 | 0.2215 | 5.789 |
| max_command_overspeed_mps | 41 | 1.49 | 0.5413 | 0 | 6.039 | 0 | 8.956 |
