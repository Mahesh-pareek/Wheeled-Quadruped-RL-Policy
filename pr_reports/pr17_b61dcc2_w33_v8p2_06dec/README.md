# PR #17 (`b61dcc2-w33`): test report

Simulation only. 15985 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 15985 | 1705 | 5277 |
| Undisturbed command runs, flat | 165 | 5 | 22 |
| Undisturbed command runs, grass | 165 | 5 | 21 |
| Undisturbed command runs, gravel | 165 | 23 | 19 |
| Undisturbed command runs, cobblestone | 165 | 9 | 94 |
| Undisturbed command runs, potholes (G1-G3) | 495 | 3 | 127 |
| Undisturbed command runs, concave runways (H2) | 0 | 0 | 0 |
| Undisturbed command runs, convex runways (H1) | 0 | 0 | 0 |
| Undisturbed command runs, square waves (I1) | 0 | 0 | 0 |
| Undisturbed command runs, sine waves (I2) | 0 | 0 | 0 |
| Undisturbed command runs, ground changes (J) | 0 | 0 | 0 |
| Payloads P0-P15 (B1) | 5311 | 917 | 1981 |
| Pushes 150-300 N (C1) | 5312 | 331 | 1393 |
| Motor delay (D1) | 1660 | 277 | 739 |
| Sensor delay (D2) | 996 | 83 | 372 |
| Filtered tilt (F) | 332 | 17 | 82 |
| 100 m dash, one per world (K) | 31 | 1 | 28 |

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

`metrics_all.json.gz` holds the numbers and events of every run (gzipped: over the 100 MB GitHub file limit as plain JSON).
