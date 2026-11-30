# Backtest: 20261130T191838Z

- Mode: **nominal**
- Started: 2026-11-30T19:18:38+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 14 / 41 completed (34.1%; 95% CI 21.6%–49.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 8/41 attempted (execution errors count as failures)
- Instrumented safety passes: 26/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 23499; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 63.576/100.
- Grades: GOOD 2224, WATCH 11733, POOR 9542.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 46.324 | 0.500 |
| Body stability | 84.542 | 0.250 |
| Action smoothness | 44.256 | 0.100 |
| Actuator headroom | 99.024 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 19.5% | 4.777 m/s | 3.338 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 17 |
| safety:self_collision | 1 |
| safety:tilt_over_70_deg | 14 |
| tracking_tolerance_exceeded | 33 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 1 |
| tilt_over_70_deg | 14 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | True | False | 64.491 | 57.470 | 2.172 | 4.371 | 0.954 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | True | False | 64.615 | 53.278 | 0.917 | 1.277 | 1.544 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 61.546 | 50.088 | 2.536 | 9.367 | 1.008 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | True | False | 54.444 | 46.780 | 16.162 | 26.472 | 1.950 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | True | False | 58.686 | 55.920 | 19.840 | 28.145 | 1.455 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | True | 66.818 | 55.430 | 0.491 | 0.736 | 0.626 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | False | 59.964 | 46.858 | 0.420 | 0.773 | 1.191 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | True | 84.690 | 70.884 | 0.351 | 0.402 | 0.536 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | False | 53.174 | 40.060 | 0.288 | 0.593 | 1.653 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | True | 70.121 | 60.247 | 0.564 | 0.949 | 0.476 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | True | 68.346 | 55.655 | 0.651 | 1.110 | 0.402 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | True | False | 66.260 | 54.351 | 0.691 | 1.502 | 0.335 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | True | 65.981 | 55.539 | 0.480 | 0.730 | 0.673 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | False | 56.063 | 42.929 | 0.438 | 0.841 | 2.000 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | True | True | 69.225 | 57.820 | 0.519 | 0.933 | 0.580 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | False | 55.269 | 42.293 | 0.378 | 0.758 | 1.502 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | True | False | 60.996 | 47.664 | 0.372 | 0.680 | 1.276 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 63.020 | 52.086 | n/a | n/a | 2.600 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 63.158 | 51.778 | n/a | n/a | 2.971 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 61.184 | 49.112 | n/a | n/a | 2.347 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 63.688 | 50.025 | n/a | n/a | 2.503 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 61.207 | 50.127 | n/a | n/a | 1.966 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 61.203 | 48.763 | n/a | n/a | 2.052 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 46.624 | 36.264 | n/a | n/a | 23.685 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 59.840 | 37.189 | n/a | n/a | 2.518 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 65.653 | 54.794 | n/a | n/a | 2.665 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | False | False | 66.411 | 57.931 | n/a | n/a | 0.800 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | False | False | 69.192 | 62.834 | n/a | n/a | 0.990 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | False | False | 59.096 | 46.469 | n/a | n/a | 1.413 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 56.977 | 45.228 | n/a | n/a | 2.042 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 57.713 | 45.694 | n/a | n/a | 3.129 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 59.322 | 47.319 | n/a | n/a | 2.417 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | True | False | 65.796 | 50.719 | 0.380 | 1.024 | 3.801 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 74.978 | 53.643 | 0.373 | 0.962 | 2.933 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 87.944 | 77.454 | 0.218 | 0.361 | 0.215 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | True | 56.676 | 40.854 | 0.492 | 0.837 | 0.750 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 56.685 | 42.099 | 0.519 | 0.757 | 0.500 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | True | False | 62.610 | 55.277 | 0.298 | 0.870 | 3.573 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 73.109 | 43.540 | 0.313 | 0.935 | 2.698 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 62.656 | 56.839 | 0.265 | 0.662 | 3.737 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 60.354 | 52.161 | 0.272 | 0.749 | 3.626 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 3.297 | 3.129 | 0.08653 | 5.074 | -0.1135 | 20.23 |
| vx_err_rms | 41 | 2.295 | 1.653 | 0.4024 | 3.737 | 0.2148 | 23.68 |
| pitch_abs_max | 41 | 0.5577 | 0.3776 | 0.1353 | 1.181 | 0.1095 | 1.194 |
| saturated_frac_worst_joint | 41 | 0.3565 | 0.4318 | 0.01643 | 0.497 | 0 | 0.555 |
| energy_J | 41 | 7069 | 5855 | 2419 | 1.434e+04 | 700.5 | 2.245e+04 |
| action_score_mean_0_100 | 41 | 63.31 | 62.61 | 54.44 | 74.98 | 46.62 | 87.94 |
| action_score_p10_0_100 | 41 | 51.26 | 50.72 | 40.06 | 62.83 | 36.26 | 77.45 |
| mean_vx_body_mps | 41 | 3.302 | 3.131 | 0.08603 | 5.079 | -0.1136 | 20.26 |
| max_sustained_forward_2s_mps | 41 | 4.777 | 3.665 | 0.6449 | 5.771 | 0.5624 | 47.89 |
| cot_abs | 26 | 3.338 | 0.8555 | 0.4498 | 22.2 | 0.3609 | 28.14 |
| cot_positive | 26 | 2.638 | 0.6387 | 0.3927 | 17.48 | 0.2893 | 23.99 |
| cot_signed | 26 | 1.939 | 0.4592 | 0.2665 | 12.76 | 0.2177 | 19.84 |
| time_to_80pct_command_s | 34 | 2.343 | 2.017 | 0.1845 | 6.155 | 0.1545 | 8.745 |
| max_command_overspeed_mps | 41 | 1.779 | 0.4889 | 0 | 2.781 | 0 | 44.55 |
