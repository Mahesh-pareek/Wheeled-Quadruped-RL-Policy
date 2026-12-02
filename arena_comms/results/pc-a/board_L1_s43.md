# pc-a L1 seed 43 (4-7 m/s band, <= 300 N), v5 vs pr50, j0/r4/r8

| policy | suite | runs | falls | self-coll cases | unsafe | mission | progress | vx mean | best 2 s | max tilt | tilt ≥17° runs | min height (runs <0.3 m) | vx settled ≤0.5/≤0.8/fail (mean abs) | over-limit runs (fell/unsafe) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pr50@s43 | L1_j0 | 112 | 2 | 1 (wheel_calf 1) | 3 | 10 | 0.75 | 4.15 | 7.80 | 70 | 40 | 0.228 (2) | 64/25/23 (0.65) | - |
| pr50@s43 | L1_r4 | 112 | 2 | 0 (0) | 2 | 21 | 0.76 | 4.24 | 8.66 | 70 | 20 | 0.300 (0) | 67/26/19 (0.61) | - |
| pr50@s43 | L1_r8 | 112 | 0 | 0 (0) | 0 | 17 | 0.77 | 4.25 | 8.13 | 35 | 11 | 0.300 (0) | 65/30/17 (0.59) | - |
| **pr50@s43** | **TOTAL** | 336 | **4** | **1** | 5 | | 0.76 | | | | **71** | **(2)** | | |
| v5@s43 | L1_j0 | 112 | 0 | 0 (0) | 0 | 16 | 0.77 | 4.28 | 8.27 | 38 | 29 | 0.303 (0) | 59/24/29 (0.62) | - |
| v5@s43 | L1_r4 | 112 | 0 | 0 (0) | 0 | 36 | 0.78 | 4.33 | 7.92 | 26 | 16 | 0.303 (0) | 61/23/28 (0.61) | - |
| v5@s43 | L1_r8 | 112 | 0 | 0 (0) | 0 | 41 | 0.78 | 4.33 | 8.49 | 26 | 13 | 0.303 (0) | 61/23/28 (0.62) | - |
| **v5@s43** | **TOTAL** | 336 | **0** | **0** | 0 | | 0.78 | | | | **58** | **(0)** | | |

| policy | 0-1 m/s | 1-3 m/s | 3-4 m/s | 4-5 m/s | 5-6 m/s | 6-7 m/s | 7-8 m/s | 8-max m/s |
|---|---|---|---|---|---|---|---|---|
| pr50@s43 | - | 0/0 of 24 | - | - | 0/0 of 120 | 4/5 of 168 | - | 0/0 of 24 |
| v5@s43 | - | 0/0 of 24 | - | - | 0/0 of 120 | 0/0 of 168 | - | 0/0 of 24 |

cells: falls/unsafe of runs, binned by the run's base cmd_vx

## L1_j0 per scenario (v5 / pr50)
```
cruise5_shove300_side              0/0 | 4/0 | 0/0 | 0.32/0.36 | 0.90/0.90 | 5.9/6.0 | {'tracking_tolerance_exceeded': 8}
cruise6_shove300_side_high         0/0 | 0/0 | 6/8 | 0.32/0.34 | 0.81/0.75 | 6.9/6.7 | {'tracking_tolerance_exceeded': 8, 'safety:self_collision': 1}
cruise6p5_shove300_diag_rear       0/1 | 0/0 | 8/8 | 0.32/0.23 | 0.72/0.67 | 7.0/6.9 | {'tracking_tolerance_exceeded': 8, 'safety:tilt_over_70_deg': 1}
cruise5p5_alternating_250x2        0/0 | 2/0 | 0/1 | 0.33/0.35 | 0.86/0.84 | 6.4/6.3 | {'tracking_tolerance_exceeded': 8}
turn6_wz0p8_shove300_out           0/0 | 0/0 | 8/6 | 0.32/0.33 | 0.61/0.58 | 4.5/4.2 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
turn_entry_at_5p5                  0/0 | 4/4 | 4/8 | 0.32/0.33 | 0.66/0.68 | 5.3/5.3 | {'insufficient_progress': 4, 'tracking_tolerance_exceeded': 4}
brake6_to_0_shoved                 0/1 | 0/0 | 1/3 | 0.33/0.30 | 0.58/0.55 | 5.6/5.5 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
brake6p5_to_2_handover_slow        0/0 | 0/0 | 0/1 | 0.32/0.34 | 0.78/0.71 | 5.8/5.7 | {'tracking_tolerance_exceeded': 8}
accel2_to_6_through_3p05           0/0 | 0/2 | 0/0 | 0.32/0.34 | 0.88/0.86 | 6.8/6.7 | {'tracking_tolerance_exceeded': 6}
decel8p5_to_5_out_of_sprint        0/0 | 0/0 | 0/1 | 0.30/0.30 | 0.72/0.72 | 7.1/6.6 | {'tracking_tolerance_exceeded': 8}
accel5_to_7p5_into_sprint          0/0 | 1/0 | 0/2 | 0.32/0.35 | 0.77/0.75 | 8.3/7.8 | {'tracking_tolerance_exceeded': 8}
cruise6_grip0p5_shove300           0/0 | 0/0 | 0/0 | 0.33/0.35 | 0.83/0.81 | 6.8/6.8 | {'tracking_tolerance_exceeded': 8}
cruise5_7kg_offcentre_shove300     0/0 | 5/4 | 0/0 | 0.32/0.34 | 0.88/0.87 | 5.7/5.7 | {'tracking_tolerance_exceeded': 4}
upright_only_cruise6_three_shoves3 0/0 | 0/0 | 2/2 | 0.33/0.35 | 0.82/0.79 | 6.8/6.7 | {'tracking_tolerance_exceeded': 8}
```
motor gate: pr50@s43 vs v5@s43, 112 paired cases, suites L1_j0
| thigh | tau_rms | 14.52 | 14.99 | +3.2 % | +3 % | **NO** |
| thigh | mech_power_mean_abs | 43.85 | 45.26 | +3.2 % | +3 % | **NO** |
motor gate overall: FAIL

## L1_r4 per scenario (v5 / pr50)
```
cruise5_shove300_side              0/0 | 6/4 | 0/0 | 0.32/0.36 | 0.91/0.90 | 6.0/6.0 | {'tracking_tolerance_exceeded': 4}
cruise6_shove300_side_high         0/0 | 0/3 | 4/5 | 0.32/0.35 | 0.82/0.78 | 6.9/6.7 | {'tracking_tolerance_exceeded': 5}
cruise6p5_shove300_diag_rear       0/0 | 0/0 | 0/3 | 0.33/0.35 | 0.76/0.72 | 7.1/6.9 | {'tracking_tolerance_exceeded': 8}
cruise5p5_alternating_250x2        0/0 | 8/0 | 0/0 | 0.33/0.35 | 0.87/0.85 | 6.4/6.3 | {'tracking_tolerance_exceeded': 8}
turn6_wz0p8_shove300_out           0/0 | 0/0 | 8/2 | 0.32/0.33 | 0.61/0.58 | 4.5/4.2 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
turn_entry_at_5p5                  0/0 | 4/4 | 4/8 | 0.32/0.33 | 0.66/0.68 | 5.3/5.3 | {'insufficient_progress': 4, 'tracking_tolerance_exceeded': 4}
brake6_to_0_shoved                 0/2 | 0/0 | 0/2 | 0.33/0.30 | 0.58/0.55 | 5.5/5.5 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
brake6p5_to_2_handover_slow        0/0 | 0/0 | 0/0 | 0.32/0.35 | 0.77/0.70 | 5.8/5.7 | {'tracking_tolerance_exceeded': 8}
accel2_to_6_through_3p05           0/0 | 1/4 | 0/0 | 0.31/0.35 | 0.90/0.90 | 6.8/6.7 | {'tracking_tolerance_exceeded': 4}
decel8p5_to_5_out_of_sprint        0/0 | 0/0 | 0/0 | 0.30/0.30 | 0.72/0.72 | 7.0/6.6 | {'tracking_tolerance_exceeded': 8}
accel5_to_7p5_into_sprint          0/0 | 4/2 | 0/0 | 0.32/0.35 | 0.78/0.81 | 7.9/8.7 | {'tracking_tolerance_exceeded': 6}
cruise6_grip0p5_shove300           0/0 | 5/0 | 0/0 | 0.33/0.35 | 0.84/0.82 | 6.9/6.8 | {'tracking_tolerance_exceeded': 8}
cruise5_7kg_offcentre_shove300     0/0 | 8/4 | 0/0 | 0.32/0.34 | 0.88/0.88 | 5.7/5.7 | {'tracking_tolerance_exceeded': 4}
upright_only_cruise6_three_shoves3 0/0 | 0/0 | 0/0 | 0.33/0.35 | 0.83/0.80 | 6.9/6.7 | {'tracking_tolerance_exceeded': 8}
```
motor gate: pr50@s43 vs v5@s43, 112 paired cases, suites L1_r4
| thigh | tau_rms | 14.57 | 15.15 | +4.0 % | +3 % | **NO** |
| thigh | mech_power_mean_abs | 44.38 | 46.65 | +5.1 % | +3 % | **NO** |
| thigh | unmet_torque_mean | 0.3279 | 0.339 | +3.4 % | +3 % | **NO** |
motor gate overall: FAIL

## L1_r8 per scenario (v5 / pr50)
```
cruise5_shove300_side              0/0 | 8/4 | 0/0 | 0.32/0.36 | 0.91/0.90 | 6.0/6.0 | {'tracking_tolerance_exceeded': 4}
cruise6_shove300_side_high         0/0 | 1/1 | 1/1 | 0.32/0.35 | 0.82/0.79 | 6.8/6.7 | {'tracking_tolerance_exceeded': 7}
cruise6p5_shove300_diag_rear       0/0 | 0/0 | 0/1 | 0.33/0.35 | 0.77/0.73 | 7.1/6.9 | {'tracking_tolerance_exceeded': 8}
cruise5p5_alternating_250x2        0/0 | 8/0 | 0/0 | 0.33/0.35 | 0.87/0.85 | 6.4/6.3 | {'tracking_tolerance_exceeded': 8}
turn6_wz0p8_shove300_out           0/0 | 0/0 | 8/0 | 0.32/0.33 | 0.61/0.58 | 4.5/4.2 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
turn_entry_at_5p5                  0/0 | 4/4 | 4/8 | 0.32/0.33 | 0.66/0.68 | 5.3/5.3 | {'insufficient_progress': 4, 'tracking_tolerance_exceeded': 4}
brake6_to_0_shoved                 0/0 | 0/0 | 0/1 | 0.33/0.35 | 0.58/0.55 | 5.5/5.5 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
brake6p5_to_2_handover_slow        0/0 | 0/0 | 0/0 | 0.32/0.35 | 0.77/0.70 | 5.8/5.7 | {'tracking_tolerance_exceeded': 8}
accel2_to_6_through_3p05           0/0 | 2/4 | 0/0 | 0.33/0.35 | 0.89/0.89 | 6.8/6.7 | {'tracking_tolerance_exceeded': 4}
decel8p5_to_5_out_of_sprint        0/0 | 0/0 | 0/0 | 0.30/0.30 | 0.72/0.72 | 7.0/6.6 | {'tracking_tolerance_exceeded': 8}
accel5_to_7p5_into_sprint          0/0 | 4/0 | 0/0 | 0.32/0.35 | 0.79/0.83 | 8.5/8.1 | {'tracking_tolerance_exceeded': 8}
cruise6_grip0p5_shove300           0/0 | 6/0 | 0/0 | 0.33/0.35 | 0.84/0.82 | 6.9/6.8 | {'tracking_tolerance_exceeded': 8}
cruise5_7kg_offcentre_shove300     0/0 | 8/4 | 0/0 | 0.32/0.34 | 0.88/0.88 | 5.7/5.7 | {'tracking_tolerance_exceeded': 4}
upright_only_cruise6_three_shoves3 0/0 | 0/0 | 0/0 | 0.33/0.35 | 0.83/0.80 | 6.9/6.7 | {'tracking_tolerance_exceeded': 8}
```
motor gate: pr50@s43 vs v5@s43, 112 paired cases, suites L1_r8
| thigh | tau_rms | 14.6 | 15.16 | +3.8 % | +3 % | **NO** |
| thigh | mech_power_mean_abs | 44.45 | 46.66 | +5.0 % | +3 % | **NO** |
| thigh | unmet_torque_mean | 0.3276 | 0.3399 | +3.8 % | +3 % | **NO** |
motor gate overall: FAIL
