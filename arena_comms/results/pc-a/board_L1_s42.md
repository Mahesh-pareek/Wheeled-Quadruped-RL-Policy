# pc-a L1 (4-7 m/s band, shoves <= 300 N) seed 42, jerk variants j0 / r4 / r8 (fixed duration: combined shape + impulse)

| policy | suite | runs | falls | self-coll cases | unsafe | mission | progress | vx mean | best 2 s | max tilt | tilt ≥17° runs | min height (runs <0.3 m) | vx settled ≤0.5/≤0.8/fail (mean abs) | over-limit runs (fell/unsafe) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pr50 | L1_j0 | 112 | 3 | 0 (0) | 3 | 9 | 0.75 | 4.13 | 8.42 | 70 | 33 | 0.247 (5) | 59/27/26 (0.69) | - |
| pr50 | L1_r4 | 112 | 1 | 0 (0) | 1 | 15 | 0.76 | 4.24 | 7.97 | 70 | 18 | 0.298 (2) | 65/28/19 (0.59) | - |
| pr50 | L1_r8 | 112 | 0 | 0 (0) | 0 | 20 | 0.77 | 4.25 | 7.92 | 22 | 11 | 0.300 (1) | 67/26/19 (0.58) | - |
| **pr50** | **TOTAL** | 336 | **4** | **0** | 4 | | 0.76 | | | | **62** | **(8)** | | |
| v5 | L1_j0 | 112 | 0 | 0 (0) | 0 | 16 | 0.77 | 4.28 | 8.08 | 32 | 30 | 0.307 (0) | 61/26/25 (0.61) | - |
| v5 | L1_r4 | 112 | 0 | 0 (0) | 0 | 36 | 0.78 | 4.32 | 8.10 | 27 | 13 | 0.307 (0) | 61/23/28 (0.62) | - |
| v5 | L1_r8 | 112 | 0 | 0 (0) | 0 | 44 | 0.78 | 4.32 | 8.55 | 27 | 10 | 0.307 (0) | 60/24/28 (0.62) | - |
| **v5** | **TOTAL** | 336 | **0** | **0** | 0 | | 0.78 | | | | **53** | **(0)** | | |

| policy | 0-1 m/s | 1-3 m/s | 3-4 m/s | 4-5 m/s | 5-6 m/s | 6-7 m/s | 7-8 m/s | 8-max m/s |
|---|---|---|---|---|---|---|---|---|
| pr50 | - | 0/0 of 24 | - | - | 0/0 of 120 | 4/4 of 168 | - | 0/0 of 24 |
| v5 | - | 0/0 of 24 | - | - | 0/0 of 120 | 0/0 of 168 | - | 0/0 of 24 |

cells: falls/unsafe of runs, binned by the run's base cmd_vx

## L1_j0 per scenario (v5 / pr50)
```
cruise5_shove300_side              0/0 | 4/0 | 0/0 | 0.32/0.35 | 0.90/0.90 | 5.9/5.9 | {'tracking_tolerance_exceeded': 8}
cruise6_shove300_side_high         0/0 | 0/0 | 8/7 | 0.32/0.35 | 0.82/0.78 | 6.9/6.7 | {'tracking_tolerance_exceeded': 8}
cruise6p5_shove300_diag_rear       0/3 | 0/0 | 8/8 | 0.33/0.25 | 0.72/0.60 | 7.0/6.8 | {'tracking_tolerance_exceeded': 8, 'insufficient_progress': 4}
cruise5p5_alternating_250x2        0/0 | 2/0 | 0/0 | 0.33/0.35 | 0.86/0.84 | 6.4/6.3 | {'tracking_tolerance_exceeded': 8}
turn6_wz0p8_shove300_out           0/0 | 0/0 | 8/6 | 0.32/0.32 | 0.61/0.58 | 4.5/4.2 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
turn_entry_at_5p5                  0/0 | 4/4 | 4/8 | 0.31/0.34 | 0.66/0.68 | 5.3/5.3 | {'insufficient_progress': 4, 'tracking_tolerance_exceeded': 4}
brake6_to_0_shoved                 0/0 | 0/0 | 0/1 | 0.32/0.31 | 0.58/0.55 | 5.6/5.5 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
brake6p5_to_2_handover_slow        0/0 | 0/0 | 0/0 | 0.32/0.35 | 0.78/0.70 | 5.8/5.5 | {'tracking_tolerance_exceeded': 8}
accel2_to_6_through_3p05           0/0 | 0/1 | 0/0 | 0.32/0.34 | 0.88/0.87 | 6.8/6.7 | {'tracking_tolerance_exceeded': 7}
decel8p5_to_5_out_of_sprint        0/0 | 0/0 | 0/0 | 0.31/0.30 | 0.71/0.72 | 6.4/6.9 | {'tracking_tolerance_exceeded': 8}
accel5_to_7p5_into_sprint          0/0 | 0/0 | 1/1 | 0.32/0.34 | 0.77/0.76 | 8.1/8.4 | {'tracking_tolerance_exceeded': 8}
cruise6_grip0p5_shove300           0/0 | 0/0 | 0/0 | 0.33/0.35 | 0.84/0.81 | 6.8/6.7 | {'tracking_tolerance_exceeded': 8}
cruise5_7kg_offcentre_shove300     0/0 | 6/4 | 0/0 | 0.32/0.34 | 0.89/0.87 | 5.7/5.7 | {'tracking_tolerance_exceeded': 4}
upright_only_cruise6_three_shoves3 0/0 | 0/0 | 1/2 | 0.33/0.35 | 0.82/0.78 | 6.8/6.7 | {'tracking_tolerance_exceeded': 8}
```

motor gate: pr50 vs v5, 112 paired cases, suites L1_j0
| group | metric | ref mean | cand mean | change | limit | pass |
|---|---|---|---|---|---|---|
| hip | tau_rms | 7.718 | 7.487 | -3.0 % | +3 % | yes |
| hip | mech_power_mean_abs | 4.804 | 4.108 | -14.5 % | +3 % | yes |
| hip | unmet_torque_mean | 0.3088 | 0.3088 | +0.0 % | +3 % | yes |
| hip | saturated_frac | 0 | 5.206e-06 | +0.0000 | +0.01 | yes |
| thigh | tau_rms | 14.48 | 14.91 | +3.0 % | +3 % | **NO** |
| thigh | mech_power_mean_abs | 43.68 | 44.75 | +2.5 % | +3 % | yes |
| thigh | unmet_torque_mean | 0.3281 | 0.3393 | +3.4 % | +3 % | **NO** |
| thigh | saturated_frac | 0.007874 | 0.0118 | +0.0039 | +0.01 | yes |
| calf | tau_rms | 17.74 | 17.04 | -3.9 % | +3 % | yes |
| calf | mech_power_mean_abs | 39.31 | 33.79 | -14.1 % | +3 % | yes |
| calf | unmet_torque_mean | 0.7291 | 0.6796 | -6.8 % | +3 % | yes |
| calf | saturated_frac | 0.01234 | 0.006563 | -0.0058 | +0.01 | yes |
| wheel | tau_rms | 2.145 | 2.192 | +2.2 % | +3 % | yes |
| wheel | mech_power_mean_abs | 60.99 | 60.53 | -0.8 % | +3 % | yes |
| wheel | unmet_torque_mean | 0.2319 | 0.2243 | -3.3 % | +3 % | yes |
| wheel | saturated_frac | 0.4829 | 0.4505 | -0.0325 | +0.01 | yes |

motor gate overall: FAIL

## L1_r4 per scenario (v5 / pr50)
```
cruise5_shove300_side              0/0 | 4/2 | 0/0 | 0.32/0.35 | 0.90/0.90 | 5.9/5.9 | {'tracking_tolerance_exceeded': 6}
cruise6_shove300_side_high         0/0 | 1/1 | 2/3 | 0.32/0.35 | 0.82/0.79 | 6.9/6.7 | {'tracking_tolerance_exceeded': 7}
cruise6p5_shove300_diag_rear       0/0 | 0/0 | 0/4 | 0.33/0.34 | 0.76/0.72 | 7.1/6.9 | {'tracking_tolerance_exceeded': 8}
cruise5p5_alternating_250x2        0/0 | 7/0 | 0/0 | 0.33/0.35 | 0.87/0.85 | 6.5/6.3 | {'tracking_tolerance_exceeded': 8}
turn6_wz0p8_shove300_out           0/0 | 0/0 | 7/2 | 0.32/0.33 | 0.61/0.58 | 4.5/4.2 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
turn_entry_at_5p5                  0/0 | 4/4 | 4/8 | 0.31/0.34 | 0.66/0.68 | 5.3/5.3 | {'insufficient_progress': 4, 'tracking_tolerance_exceeded': 4}
brake6_to_0_shoved                 0/1 | 0/0 | 0/1 | 0.32/0.30 | 0.58/0.55 | 5.6/5.5 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
brake6p5_to_2_handover_slow        0/0 | 0/0 | 0/0 | 0.32/0.35 | 0.77/0.70 | 5.8/5.5 | {'tracking_tolerance_exceeded': 8}
accel2_to_6_through_3p05           0/0 | 3/4 | 0/0 | 0.32/0.34 | 0.89/0.89 | 6.8/6.7 | {'tracking_tolerance_exceeded': 4}
decel8p5_to_5_out_of_sprint        0/0 | 0/0 | 0/0 | 0.31/0.30 | 0.72/0.72 | 6.4/6.9 | {'tracking_tolerance_exceeded': 8}
accel5_to_7p5_into_sprint          0/0 | 4/0 | 0/0 | 0.32/0.35 | 0.77/0.81 | 8.1/8.0 | {'tracking_tolerance_exceeded': 8}
cruise6_grip0p5_shove300           0/0 | 5/0 | 0/0 | 0.33/0.35 | 0.84/0.82 | 6.9/6.8 | {'tracking_tolerance_exceeded': 8}
cruise5_7kg_offcentre_shove300     0/0 | 8/4 | 0/0 | 0.32/0.34 | 0.89/0.88 | 5.7/5.7 | {'tracking_tolerance_exceeded': 4}
upright_only_cruise6_three_shoves3 0/0 | 0/0 | 0/0 | 0.33/0.35 | 0.83/0.80 | 6.9/6.7 | {'tracking_tolerance_exceeded': 8}
```

motor gate: pr50 vs v5, 112 paired cases, suites L1_r4
| group | metric | ref mean | cand mean | change | limit | pass |
|---|---|---|---|---|---|---|
| hip | tau_rms | 7.653 | 7.375 | -3.6 % | +3 % | yes |
| hip | mech_power_mean_abs | 4.623 | 3.949 | -14.6 % | +3 % | yes |
| hip | unmet_torque_mean | 0.3088 | 0.3088 | -0.0 % | +3 % | yes |
| hip | saturated_frac | 0 | 0 | +0.0000 | +0.01 | yes |
| thigh | tau_rms | 14.57 | 15.12 | +3.8 % | +3 % | **NO** |
| thigh | mech_power_mean_abs | 44.44 | 46.56 | +4.8 % | +3 % | **NO** |
| thigh | unmet_torque_mean | 0.3291 | 0.342 | +3.9 % | +3 % | **NO** |
| thigh | saturated_frac | 0.008422 | 0.01304 | +0.0046 | +0.01 | yes |
| calf | tau_rms | 17.77 | 17.22 | -3.1 % | +3 % | yes |
| calf | mech_power_mean_abs | 39.52 | 34.13 | -13.6 % | +3 % | yes |
| calf | unmet_torque_mean | 0.7173 | 0.6757 | -5.8 % | +3 % | yes |
| calf | saturated_frac | 0.01184 | 0.006532 | -0.0053 | +0.01 | yes |
| wheel | tau_rms | 2.135 | 2.171 | +1.7 % | +3 % | yes |
| wheel | mech_power_mean_abs | 60.9 | 60.6 | -0.5 % | +3 % | yes |
| wheel | unmet_torque_mean | 0.2323 | 0.2256 | -2.9 % | +3 % | yes |
| wheel | saturated_frac | 0.4843 | 0.459 | -0.0253 | +0.01 | yes |

motor gate overall: FAIL

## L1_r8 per scenario (v5 / pr50)
```
cruise5_shove300_side              0/0 | 8/4 | 0/0 | 0.32/0.35 | 0.90/0.90 | 5.9/6.0 | {'tracking_tolerance_exceeded': 4}
cruise6_shove300_side_high         0/0 | 1/2 | 0/1 | 0.32/0.35 | 0.82/0.79 | 6.9/6.7 | {'tracking_tolerance_exceeded': 6}
cruise6p5_shove300_diag_rear       0/0 | 0/0 | 0/0 | 0.33/0.34 | 0.77/0.73 | 7.1/7.0 | {'tracking_tolerance_exceeded': 8}
cruise5p5_alternating_250x2        0/0 | 8/1 | 0/0 | 0.33/0.35 | 0.87/0.85 | 6.4/6.3 | {'tracking_tolerance_exceeded': 7}
turn6_wz0p8_shove300_out           0/0 | 0/0 | 6/2 | 0.32/0.33 | 0.61/0.58 | 4.5/4.2 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
turn_entry_at_5p5                  0/0 | 4/4 | 4/8 | 0.31/0.34 | 0.66/0.68 | 5.3/5.3 | {'insufficient_progress': 4, 'tracking_tolerance_exceeded': 4}
brake6_to_0_shoved                 0/0 | 0/0 | 0/0 | 0.32/0.35 | 0.58/0.55 | 5.6/5.5 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
brake6p5_to_2_handover_slow        0/0 | 0/0 | 0/0 | 0.32/0.34 | 0.77/0.70 | 5.8/5.5 | {'tracking_tolerance_exceeded': 8}
accel2_to_6_through_3p05           0/0 | 5/4 | 0/0 | 0.33/0.34 | 0.89/0.89 | 6.8/6.7 | {'tracking_tolerance_exceeded': 4}
decel8p5_to_5_out_of_sprint        0/0 | 0/0 | 0/0 | 0.31/0.30 | 0.72/0.72 | 6.4/6.9 | {'tracking_tolerance_exceeded': 8}
accel5_to_7p5_into_sprint          0/0 | 4/0 | 0/0 | 0.32/0.35 | 0.78/0.82 | 8.5/7.9 | {'tracking_tolerance_exceeded': 8}
cruise6_grip0p5_shove300           0/0 | 6/0 | 0/0 | 0.33/0.35 | 0.84/0.82 | 6.9/6.8 | {'tracking_tolerance_exceeded': 8}
cruise5_7kg_offcentre_shove300     0/0 | 8/5 | 0/0 | 0.32/0.34 | 0.89/0.88 | 5.7/5.7 | {'tracking_tolerance_exceeded': 3}
upright_only_cruise6_three_shoves3 0/0 | 0/0 | 0/0 | 0.33/0.35 | 0.83/0.80 | 6.9/6.7 | {'tracking_tolerance_exceeded': 8}
```

motor gate: pr50 vs v5, 112 paired cases, suites L1_r8
| group | metric | ref mean | cand mean | change | limit | pass |
|---|---|---|---|---|---|---|
| hip | tau_rms | 7.634 | 7.365 | -3.5 % | +3 % | yes |
| hip | mech_power_mean_abs | 4.55 | 3.901 | -14.3 % | +3 % | yes |
| hip | unmet_torque_mean | 0.3088 | 0.3088 | +0.0 % | +3 % | yes |
| hip | saturated_frac | 0 | 0 | +0.0000 | +0.01 | yes |
| thigh | tau_rms | 14.59 | 15.13 | +3.7 % | +3 % | **NO** |
| thigh | mech_power_mean_abs | 44.52 | 46.62 | +4.7 % | +3 % | **NO** |
| thigh | unmet_torque_mean | 0.329 | 0.3429 | +4.2 % | +3 % | **NO** |
| thigh | saturated_frac | 0.008365 | 0.01325 | +0.0049 | +0.01 | yes |
| calf | tau_rms | 17.77 | 17.21 | -3.1 % | +3 % | yes |
| calf | mech_power_mean_abs | 39.47 | 34.07 | -13.7 % | +3 % | yes |
| calf | unmet_torque_mean | 0.7202 | 0.6824 | -5.3 % | +3 % | yes |
| calf | saturated_frac | 0.01194 | 0.007032 | -0.0049 | +0.01 | yes |
| wheel | tau_rms | 2.136 | 2.169 | +1.5 % | +3 % | yes |
| wheel | mech_power_mean_abs | 60.91 | 60.56 | -0.6 % | +3 % | yes |
| wheel | unmet_torque_mean | 0.2323 | 0.2257 | -2.8 % | +3 % | yes |
| wheel | saturated_frac | 0.4849 | 0.4589 | -0.0259 | +0.01 | yes |

motor gate overall: FAIL
