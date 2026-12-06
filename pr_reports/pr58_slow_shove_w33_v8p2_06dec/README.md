# PR #58 (`2025961-slow_shove_recovery_below_3_ms-w33`): test report

Simulation only. 15986 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 15986 | 121 | 182 |
| Undisturbed command runs, flat | 165 | 0 | 0 |
| Undisturbed command runs, grass | 165 | 0 | 0 |
| Undisturbed command runs, gravel | 165 | 0 | 0 |
| Undisturbed command runs, cobblestone | 165 | 0 | 2 |
| Undisturbed command runs, potholes (G1-G3) | 495 | 0 | 0 |
| Undisturbed command runs, concave runways (H2) | 0 | 0 | 0 |
| Undisturbed command runs, convex runways (H1) | 0 | 0 | 0 |
| Undisturbed command runs, square waves (I1) | 0 | 0 | 0 |
| Undisturbed command runs, sine waves (I2) | 0 | 0 | 0 |
| Undisturbed command runs, ground changes (J) | 0 | 0 | 0 |
| Payloads P0-P15 (B1) | 5312 | 93 | 40 |
| Pushes 150-300 N (C1) | 5312 | 5 | 13 |
| Motor delay (D1) | 1660 | 8 | 102 |
| Sensor delay (D2) | 996 | 0 | 10 |
| Filtered tilt (F) | 332 | 3 | 1 |
| 100 m dash, one per world (K) | 31 | 0 | 1 |

## Wheel loop shape by speed, flat

![Wheel loop shape by speed, flat](report_full/gaitshape/flat_overlay.png)

## Gait, 4 m/s and above

![Gait, 4 m/s and above](report_full/gaitshape/flat_high.png)

## Runs tipped, terrain by commanded speed

![Runs tipped, terrain by commanded speed](report_full/fig/e_E2_tv.png)

## Velocity tracking: share of time vx is held

![Velocity tracking: share of time vx is held](report_full/fig/tr_held_vx.png)

## Torque against speed, all joints

![Torque against speed, all joints](report_full/fig/t_scatter_0.png)

`metrics_all.json` holds the numbers and events of every run.
