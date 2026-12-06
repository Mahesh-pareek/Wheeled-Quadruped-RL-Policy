# PR #51 (`bc727aff`): test report

Simulation only. 15654 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 15654 | 1093 | 1506 |
| Undisturbed command runs, flat | 165 | 4 | 0 |
| Undisturbed command runs, grass | 165 | 0 | 0 |
| Undisturbed command runs, gravel | 165 | 0 | 5 |
| Undisturbed command runs, cobblestone | 165 | 4 | 13 |
| Undisturbed command runs, potholes (G1-G3) | 495 | 2 | 7 |
| Undisturbed command runs, concave runways (H2) | 0 | 0 | 0 |
| Undisturbed command runs, convex runways (H1) | 0 | 0 | 0 |
| Undisturbed command runs, square waves (I1) | 0 | 0 | 0 |
| Undisturbed command runs, sine waves (I2) | 0 | 0 | 0 |
| Undisturbed command runs, ground changes (J) | 0 | 0 | 0 |
| Payloads P0-P15 (B1) | 5312 | 755 | 784 |
| Pushes 150-300 N (C1) | 5312 | 126 | 216 |
| Motor delay (D1) | 1660 | 64 | 259 |
| Sensor delay (D2) | 996 | 12 | 51 |
| Filtered tilt (F) | 332 | 6 | 7 |
| 100 m dash, one per world (K) | 29 | 6 | 13 |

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
