# PR #58 (`2025961-trot_2p8_to_6_ms-w45`): test report

Simulation only. 15986 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 15986 | 781 | 2161 |
| Undisturbed command runs, flat | 165 | 0 | 4 |
| Undisturbed command runs, grass | 165 | 0 | 0 |
| Undisturbed command runs, gravel | 165 | 12 | 12 |
| Undisturbed command runs, cobblestone | 165 | 4 | 40 |
| Undisturbed command runs, potholes (G1-G3) | 495 | 7 | 27 |
| Undisturbed command runs, concave runways (H2) | 0 | 0 | 0 |
| Undisturbed command runs, convex runways (H1) | 0 | 0 | 0 |
| Undisturbed command runs, square waves (I1) | 0 | 0 | 0 |
| Undisturbed command runs, sine waves (I2) | 0 | 0 | 0 |
| Undisturbed command runs, ground changes (J) | 0 | 0 | 0 |
| Payloads P0-P15 (B1) | 5312 | 419 | 846 |
| Pushes 150-300 N (C1) | 5312 | 137 | 500 |
| Motor delay (D1) | 1660 | 79 | 330 |
| Sensor delay (D2) | 996 | 16 | 120 |
| Filtered tilt (F) | 332 | 9 | 29 |
| 100 m dash, one per world (K) | 31 | 2 | 11 |

## Wheel loop shape by speed, flat

![Wheel loop shape by speed, flat](report_full/gaitshape/flat_overlay.png)

## Gait, 4 m/s and above

![Gait, 4 m/s and above](report_full/gaitshape/flat_high.png)

## Runs tipped, terrain by commanded speed

![Runs tipped, terrain by commanded speed](report_full/fig/e_E2_tv.png)

## Erraticness cutoff method

![Erraticness cutoff method](report_full/fig/method_flat_5.png)

## Velocity tracking: share of time vx is held

![Velocity tracking: share of time vx is held](report_full/fig/tr_held_vx.png)

## Torque against speed, all joints

![Torque against speed, all joints](report_full/fig/t_scatter_0.png)

`metrics_all.json` holds the numbers and events of every run.
