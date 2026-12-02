# pc-a seed 42 (stress, 8 trials, bench leg curve)

| policy | suite | runs | falls | self-coll cases | unsafe | mission | progress | vx mean | best 2 s | max tilt | tilt ≥17° runs | min height (runs <0.3 m) | over-limit runs (fell/unsafe) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pr50 | L0a | 56 | 8 | 0 (0) | 8 | 28 | 0.91 | 1.56 | 3.87 | 71 | 17 | 0.236 (7) | - |
| pr50 | L0b | 96 | 1 | 1 (spike_thigh 1) | 2 | 12 | 0.69 | 3.65 | 8.64 | 70 | 23 | 0.144 (9) | - |
| **pr50** | **TOTAL** | 152 | **9** | **1** | 10 | | 0.80 | | | | **40** | **(16)** | |
| v5 | L0a | 56 | 8 | 0 (0) | 8 | 32 | 0.91 | 1.57 | 3.88 | 71 | 16 | 0.236 (7) | - |
| v5 | L0b | 96 | 0 | 1 (spike_thigh 1) | 1 | 24 | 0.70 | 3.69 | 8.18 | 34 | 22 | 0.286 (8) | - |
| **v5** | **TOTAL** | 152 | **8** | **1** | 9 | | 0.81 | | | | **38** | **(15)** | |

## Per scenario (v5 / pr50)

```

L0b: scenario | fell | mission | tilt>=17 | min h | progress | best2s | pr50 mission reasons
full_speed_flat_8                  0/0 | 0/0 | 0/0 | 0.30/0.30 | 0.63/0.65 | 7.8/8.6 | {'tracking_tolerance_exceeded': 8, 'insufficient_progress': 4}
full_speed_lowgrip_7p5             0/0 | 1/1 | 0/0 | 0.32/0.32 | 0.70/0.70 | 8.2/8.3 | {'tracking_tolerance_exceeded': 7}
lat_impulse_350_at_6               0/1 | 0/0 | 8/8 | 0.30/0.24 | 0.76/0.68 | 6.7/6.5 | {'tracking_tolerance_exceeded': 8, 'insufficient_progress': 2}
double_diag_impulse_at_4           0/0 | 8/7 | 0/0 | 0.33/0.33 | 0.93/0.94 | 4.5/4.6 | {'tracking_tolerance_exceeded': 1}
payload_9kg_offcentre_at_6         0/0 | 3/0 | 0/0 | 0.32/0.33 | 0.75/0.79 | 6.4/6.3 | {'tracking_tolerance_exceeded': 8}
weak_motors_7kg_at_5               0/0 | 8/4 | 0/0 | 0.32/0.34 | 0.88/0.91 | 5.8/5.8 | {'tracking_tolerance_exceeded': 4}
grip_drop_at_6                     0/0 | 4/0 | 0/0 | 0.33/0.35 | 0.87/0.85 | 6.9/6.8 | {'tracking_tolerance_exceeded': 8}
brake_while_pushed_from_7          0/0 | 0/0 | 2/3 | 0.33/0.35 | 0.52/0.48 | 6.2/5.7 | {'insufficient_progress': 8, 'tracking_tolerance_exceeded': 8}
curb_10cm_at_4                     0/0 | 0/0 | 4/4 | 0.29/0.14 | 0.77/0.74 | 4.3/4.3 | {'terrain_coverage_exit': 8, 'tracking_tolerance_exceeded': 3}
rubble_8cm_at_3                    0/0 | 0/0 | 0/0 | 0.36/0.36 | 0.80/0.80 | 2.8/2.8 | {'terrain_coverage_exit': 8, 'tracking_tolerance_exceeded': 8}
roots_6cm_at_5                     0/0 | 0/0 | 0/0 | 0.35/0.37 | 0.70/0.70 | 5.3/5.2 | {'terrain_coverage_exit': 8, 'tracking_tolerance_exceeded': 8}
upright_only_stand_shove_8kg       0/0 | 0/0 | 8/8 | 0.35/0.35 | 0.10/0.10 | 0.1/0.1 | {'tracking_tolerance_exceeded': 8}

L0a: scenario | fell | mission | tilt>=17 | min h | progress | best2s | pr50 mission reasons
holdout_drop_2m                    8/8 | 0/0 | 8/8 | 0.24/0.24 | 1.00/1.00 | 1.3/1.3 | {'safety:tilt_over_70_deg': 8, 'tracking_tolerance_exceeded': 7}
holdout_steep_uphill               0/0 | 0/0 | 8/8 | 0.33/0.33 | 0.50/0.50 | 2.1/2.1 | {'tracking_tolerance_exceeded': 8, 'insufficient_progress': 4}
holdout_moving_push                0/0 | 8/8 | 0/0 | 0.41/0.41 | 1.00/1.00 | 2.2/2.2 | {}
holdout_high_speed_consecutive_lat 0/0 | 4/0 | 0/1 | 0.31/0.34 | 0.94/0.91 | 3.9/3.9 | {'tracking_tolerance_exceeded': 8}
holdout_off_center_lateral_impulse 0/0 | 4/4 | 0/0 | 0.41/0.41 | 0.95/0.95 | 2.6/2.6 | {'tracking_tolerance_exceeded': 4}
holdout_spring_mass_oscillation    0/0 | 8/8 | 0/0 | 0.41/0.41 | 1.00/1.00 | 2.2/2.2 | {}
holdout_10kg_payload_extension     0/0 | 8/8 | 0/0 | 0.37/0.37 | 1.00/1.00 | 1.1/1.1 | {}
```
