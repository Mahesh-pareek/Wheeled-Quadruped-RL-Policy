# pc-a seed 43 (stress, 8 trials, bench leg curve). L0b here is the pre-cap 7a2f1d1 build: lat_impulse_350_at_6 (350 N) and upright_only_stand_shove_8kg (450 N) are over the 300 N cap.

| policy | suite | runs | falls | self-coll cases | unsafe | mission | progress | vx mean | best 2 s | max tilt | tilt ≥17° runs | min height (runs <0.3 m) | over-limit runs (fell/unsafe) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pr50@s43 | L0a | 56 | 8 | 0 (0) | 8 | 30 | 0.91 | 1.55 | 3.87 | 70 | 17 | 0.235 (6) | - |
| pr50@s43 | L0b | 96 | 1 | 3 (hip_calf 2, spike_thigh 1) | 4 | 13 | 0.69 | 3.62 | 8.15 | 70 | 23 | 0.160 (11) | - |
| **pr50@s43** | **TOTAL** | 152 | **9** | **3** | 12 | | 0.80 | | | | **40** | **(17)** | |
| v5@s43 | L0a | 56 | 8 | 0 (0) | 8 | 34 | 0.91 | 1.57 | 3.86 | 70 | 16 | 0.235 (6) | - |
| v5@s43 | L0b | 96 | 1 | 0 (0) | 1 | 25 | 0.70 | 3.68 | 7.80 | 70 | 25 | 0.276 (5) | - |
| **v5@s43** | **TOTAL** | 152 | **9** | **0** | 9 | | 0.81 | | | | **41** | **(11)** | |

| policy | 0-1 m/s | 1-3 m/s | 3-4 m/s | 4-5 m/s | 5-6 m/s | 6-7 m/s | 7-8 m/s | 8-max m/s |
|---|---|---|---|---|---|---|---|---|
| pr50@s43 | 8/8 of 24 | 0/0 of 32 | 0/0 of 16 | 0/1 of 16 | 0/0 of 16 | 1/3 of 24 | 0/0 of 16 | 0/0 of 8 |
| v5@s43 | 8/8 of 24 | 0/0 of 32 | 0/0 of 16 | 0/0 of 16 | 0/0 of 16 | 1/1 of 24 | 0/0 of 16 | 0/0 of 8 |

cells: falls/unsafe of runs, binned by the run's base cmd_vx

```

L0b: scenario | fell | mission | tilt>=17 | min h | progress | best2s | pr50@s43 mission reasons
full_speed_flat_8                  0/0 | 0/0 | 0/0 | 0.29/0.30 | 0.63/0.62 | 7.8/7.0 | {'tracking_tolerance_exceeded': 8, 'insufficient_progress': 4}
full_speed_lowgrip_7p5             0/0 | 3/1 | 0/0 | 0.32/0.33 | 0.69/0.71 | 7.8/8.2 | {'tracking_tolerance_exceeded': 7}
lat_impulse_350_at_6               1/1 | 0/0 | 8/8 | 0.31/0.25 | 0.76/0.67 | 6.7/6.5 | {'tracking_tolerance_exceeded': 8, 'insufficient_progress': 3}
double_diag_impulse_at_4           0/0 | 8/8 | 0/0 | 0.32/0.34 | 0.93/0.94 | 4.5/4.6 | {}
payload_9kg_offcentre_at_6         0/0 | 2/0 | 0/0 | 0.32/0.33 | 0.75/0.79 | 6.3/6.3 | {'tracking_tolerance_exceeded': 8}
weak_motors_7kg_at_5               0/0 | 8/4 | 0/0 | 0.32/0.34 | 0.88/0.91 | 5.8/5.8 | {'tracking_tolerance_exceeded': 4}
grip_drop_at_6                     0/0 | 4/0 | 0/0 | 0.33/0.35 | 0.86/0.85 | 6.9/6.8 | {'tracking_tolerance_exceeded': 8}
brake_while_pushed_from_7          0/0 | 0/0 | 2/1 | 0.33/0.35 | 0.52/0.49 | 6.3/6.0 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
curb_10cm_at_4                     0/0 | 0/0 | 7/6 | 0.28/0.16 | 0.77/0.69 | 4.3/4.3 | {'terrain_coverage_exit': 7, 'tracking_tolerance_exceeded': 4}
rubble_8cm_at_3                    0/0 | 0/0 | 0/0 | 0.35/0.35 | 0.80/0.80 | 2.8/2.8 | {'terrain_coverage_exit': 8, 'tracking_tolerance_exceeded': 8}
roots_6cm_at_5                     0/0 | 0/0 | 0/0 | 0.34/0.37 | 0.70/0.70 | 5.2/5.2 | {'terrain_coverage_exit': 8, 'tracking_tolerance_exceeded': 8}
upright_only_stand_shove_8kg       0/0 | 0/0 | 8/8 | 0.35/0.35 | 0.09/0.09 | 0.1/0.1 | {'tracking_tolerance_exceeded': 8}

L0a: scenario | fell | mission | tilt>=17 | min h | progress | best2s | pr50@s43 mission reasons
holdout_drop_2m                    8/8 | 0/0 | 8/8 | 0.23/0.23 | 1.00/1.00 | 1.3/1.3 | {'safety:tilt_over_70_deg': 8, 'tracking_tolerance_exceeded': 7}
holdout_steep_uphill               0/0 | 0/0 | 8/8 | 0.34/0.33 | 0.50/0.50 | 2.1/2.1 | {'tracking_tolerance_exceeded': 8, 'insufficient_progress': 4}
holdout_moving_push                0/0 | 8/8 | 0/0 | 0.41/0.41 | 1.00/1.00 | 2.2/2.2 | {}
holdout_high_speed_consecutive_lat 0/0 | 4/0 | 0/1 | 0.31/0.35 | 0.94/0.90 | 3.9/3.9 | {'tracking_tolerance_exceeded': 8}
holdout_off_center_lateral_impulse 0/0 | 6/6 | 0/0 | 0.41/0.41 | 0.95/0.95 | 2.6/2.6 | {'tracking_tolerance_exceeded': 2}
holdout_spring_mass_oscillation    0/0 | 8/8 | 0/0 | 0.41/0.41 | 1.00/1.00 | 2.2/2.2 | {}
holdout_10kg_payload_extension     0/0 | 8/8 | 0/0 | 0.37/0.37 | 1.00/1.00 | 1.1/1.1 | {}
```
