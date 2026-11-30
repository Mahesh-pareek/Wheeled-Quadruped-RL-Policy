# Backtest: 20261130T191737Z

- Mode: **nominal**
- Started: 2026-11-30T19:17:37+00:00
- Cases: 41/41 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 15 / 41 completed (36.6%; 95% CI 23.6%–51.9%)

- Commands outside deploy.yaml bounds: 1; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/41 attempted (execution errors count as failures)
- Instrumented safety passes: 19/41
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 17751; unobserved final actions: 41; invalid-state rows: 0.
- Mean action outcome score: 65.708/100.
- Grades: GOOD 2382, WATCH 9650, POOR 5719.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 52.839 | 0.500 |
| Body stability | 85.650 | 0.250 |
| Action smoothness | 34.343 | 0.100 |
| Actuator headroom | 96.276 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 41 | 2.4% | 3.867 m/s | 1.862 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 12 |
| safety:self_collision | 7 |
| safety:tilt_over_70_deg | 15 |
| tracking_tolerance_exceeded | 39 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 7 |
| tilt_over_70_deg | 15 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_mx_stairs_h10_1mps_t001` | completed | 3424616883 | False | False | 77.565 | 67.191 | n/a | n/a | 0.360 |
| `0002_mx_stairs_h10_2-5mps_t001` | completed | 1900414414 | False | False | 68.993 | 64.448 | n/a | n/a | 1.307 |
| `0003_mx_stairs_h12_1mps_t001` | completed | 3731771670 | True | False | 64.241 | 43.380 | 10.120 | 20.841 | 1.308 |
| `0004_mx_stairs_h12_2mps_t001` | completed | 1019297741 | False | False | 74.964 | 68.631 | n/a | n/a | 0.930 |
| `0005_mx_org_stairs_1-5mps_t001` | completed | 2188125192 | False | False | 59.726 | 39.589 | n/a | n/a | 1.381 |
| `0006_mx_competition_rough_holdout_3mps_t001` | completed | 4063916860 | True | False | 74.983 | 65.874 | 0.466 | 0.690 | 0.552 |
| `0007_mx_competition_rough_holdout_5mps_t001` | completed | 2328605580 | True | False | 62.836 | 56.185 | 0.404 | 0.898 | 1.434 |
| `0008_mx_uneven_h08_3mps_t001` | completed | 466687560 | True | False | 77.221 | 67.182 | 0.318 | 0.478 | 0.516 |
| `0009_mx_uneven_h08_6mps_t001` | completed | 2699792523 | True | False | 62.442 | 54.012 | 0.298 | 0.769 | 1.458 |
| `0010_mx_stride_it30v2_rubble0-08_2mps_t001` | completed | 2303148341 | True | False | 78.690 | 70.176 | 0.453 | 0.707 | 0.339 |
| `0011_mx_stride_it30v2_rubble0-12_2mps_t001` | completed | 3411265978 | True | False | 73.927 | 65.348 | 0.541 | 0.922 | 0.462 |
| `0012_mx_stride_it30v2_rubble0-14_1-5mps_t001` | completed | 3631018421 | False | False | 68.597 | 54.130 | n/a | n/a | 0.388 |
| `0013_mx_concave_potholes_h14_3mps_t001` | completed | 2602252687 | True | False | 76.180 | 66.070 | 0.464 | 0.694 | 0.506 |
| `0014_mx_concave_potholes_h14_6mps_t001` | completed | 3996197123 | True | False | 62.045 | 54.318 | 0.409 | 0.958 | 1.539 |
| `0015_mx_concave_potholes_h20_2mps_t001` | completed | 1750058421 | False | False | 72.886 | 59.052 | n/a | n/a | 0.732 |
| `0016_mx_adv_root_6cm_6mps_t001` | completed | 1431243757 | True | False | 63.343 | 56.508 | 0.381 | 0.915 | 1.261 |
| `0017_mx_curb_10cm_5mps_5kg_t001` | completed | 2383994222 | False | False | 67.800 | 61.127 | n/a | n/a | 2.392 |
| `0018_mx_surface_sand_s24_5mps_t001` | completed | 2623977382 | False | False | 59.861 | 51.579 | n/a | n/a | 2.150 |
| `0019_mx_surface_mud_s25_5mps_t001` | completed | 3824647985 | False | False | 58.466 | 50.791 | n/a | n/a | 2.557 |
| `0020_mx_surface_gravel_s19_5mps_t001` | completed | 2983546871 | False | False | 59.932 | 48.907 | n/a | n/a | 1.983 |
| `0021_mx_surface_wet_marble_s0_5mps_t001` | completed | 1573098756 | False | False | 57.815 | 48.812 | n/a | n/a | 2.447 |
| `0022_mx_surface_wood_s20_5mps_t001` | completed | 2456184261 | False | False | 60.224 | 44.986 | n/a | n/a | 1.886 |
| `0023_mx_surface_dirt_s22_5mps_t001` | completed | 2540081017 | False | False | 58.375 | 36.989 | n/a | n/a | 2.043 |
| `0024_mx_surface_wet_grass_s26_5mps_t001` | completed | 1697959034 | False | False | 55.382 | 33.255 | n/a | n/a | 2.284 |
| `0025_mx_surface_wet_marble_s0_5mps_5kg_t001` | completed | 3883815895 | False | False | 58.085 | 44.319 | n/a | n/a | 2.491 |
| `0026_mx_surface_sand_s24_5mps_10kg_t001` | completed | 1973737523 | False | False | 63.482 | 55.520 | n/a | n/a | 2.272 |
| `0027_mx_mu0-06_2mps_t001` | completed | 1414822882 | False | False | 57.645 | 52.562 | n/a | n/a | 1.722 |
| `0028_mx_mu0-12_3mps_t001` | completed | 1339214967 | True | False | 64.677 | 54.137 | 0.545 | 1.134 | 0.989 |
| `0029_mx_mu0-20_4mps_t001` | completed | 3764447057 | False | False | 61.759 | 51.131 | n/a | n/a | 1.581 |
| `0030_mx_transition_grass_wet_marble_s22_5mps_t001` | completed | 3672600848 | False | False | 57.659 | 47.627 | n/a | n/a | 2.001 |
| `0031_mx_transition_pavement_gravel_s19_6mps_t001` | completed | 2295505914 | False | False | 57.421 | 46.935 | n/a | n/a | 2.576 |
| `0032_mx_transition_grass_wood_s20_6mps_t001` | completed | 773432033 | False | False | 61.484 | 51.662 | n/a | n/a | 2.168 |
| `0033_mx_stop_go_8-5_t001` | completed | 1846263618 | False | False | 59.328 | 52.207 | n/a | n/a | 4.153 |
| `0034_mx_emergency_stop_8_t001` | completed | 1823578815 | True | False | 72.064 | 50.955 | 0.437 | 1.074 | 2.659 |
| `0035_mx_reverse_1mps_t001` | completed | 1107094902 | True | True | 83.870 | 75.699 | 0.276 | 0.436 | 0.292 |
| `0036_mx_zigzag_4mps_t001` | completed | 731681622 | True | False | 56.212 | 45.396 | 0.449 | 0.801 | 0.984 |
| `0037_mx_zigzag_with_strafe_3mps_t001` | completed | 677045531 | True | False | 58.649 | 47.944 | 0.465 | 0.663 | 0.500 |
| `0038_mx_friction_drop_dash_8-5_t001` | completed | 470371424 | True | False | 58.855 | 50.680 | 0.341 | 0.862 | 2.793 |
| `0039_mx_friction_drop_brake_7_t001` | completed | 2128282015 | True | False | 67.768 | 45.878 | 0.471 | 1.080 | 2.586 |
| `0040_mx_dash_8-5_10kg_t001` | completed | 3445518874 | True | False | 65.078 | 58.857 | 0.298 | 0.716 | 3.123 |
| `0041_mx_dash_8-5_offcentre_payload_t001` | completed | 2299197909 | True | False | 61.171 | 52.804 | 0.313 | 0.743 | 3.114 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 41 | 3.244 | 3.208 | 0.2945 | 5.736 | 0.05503 | 6.384 |
| vx_err_rms | 41 | 1.664 | 1.581 | 0.3599 | 3.114 | 0.292 | 4.153 |
| pitch_abs_max | 41 | 0.4941 | 0.3202 | 0.105 | 1.174 | 0.09939 | 1.204 |
| saturated_frac_worst_joint | 41 | 0.6875 | 0.9968 | 0.02357 | 0.9996 | 0 | 0.9998 |
| energy_J | 41 | 7005 | 5304 | 382.3 | 1.706e+04 | 245.8 | 2.641e+04 |
| action_score_mean_0_100 | 41 | 64.92 | 62.44 | 57.42 | 77.57 | 55.38 | 83.87 |
| action_score_p10_0_100 | 41 | 53.97 | 52.56 | 39.59 | 68.63 | 33.26 | 75.7 |
| mean_vx_body_mps | 41 | 3.251 | 3.214 | 0.2945 | 5.741 | 0.05589 | 6.389 |
| max_sustained_forward_2s_mps | 41 | 3.867 | 4.612 | 0 | 6.424 | 0 | 7.116 |
| cot_abs | 19 | 1.862 | 0.8012 | 0.4739 | 3.104 | 0.4365 | 20.84 |
| cot_positive | 19 | 1.39 | 0.6017 | 0.3939 | 2.303 | 0.3563 | 15.48 |
| cot_signed | 19 | 0.9185 | 0.4369 | 0.2958 | 1.503 | 0.2761 | 10.12 |
| time_to_80pct_command_s | 37 | 1.812 | 1.538 | 0.2913 | 4.441 | 0.1845 | 5.487 |
| max_command_overspeed_mps | 41 | 0.8483 | 0.5669 | 0 | 2.241 | 0 | 4.494 |
