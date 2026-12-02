# PR #14 (`d38256b`): test report

Simulation only. 5820 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 5820 | 711 | 747 |
| Command runs, flat, grass, gravel | 1452 | 55 | 25 |
| Command runs, 15° ramps | 352 | 56 | 63 |
| Command runs, 25° ramps | 352 | 140 | 137 |
| Payloads, level ground | 480 | 38 | 27 |
| Motor delay, level ground | 240 | 8 | 11 |
| Pushes, level ground | 1392 | 86 | 120 |
| Braking, level ground | 175 | 2 | 7 |

## Wheel loop shape by speed, flat

![Wheel loop shape by speed, flat](report_full/gaitshape/flat_overlay.png)

## Gait, 4 m/s and above

![Gait, 4 m/s and above](report_full/gaitshape/flat_high.png)

## Runs tipped, terrain by commanded speed

![Runs tipped, terrain by commanded speed](report_full/fig/e_E2_tv.png)

## Erraticness cutoff method

![Erraticness cutoff method](report_full/fig/method_flat_5.png)

## Torque against speed, all joints

![Torque against speed, all joints](report_full/fig/t_scatter_0.png)

`metrics_all.json` holds the numbers and events of every run.
