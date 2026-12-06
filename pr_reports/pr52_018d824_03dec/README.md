# PR #52 (`018d824`): test report

Simulation only. 11119 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 11119 | 630 | 588 |
| Command runs, flat, grass, gravel | 1452 | 2 | 9 |
| Command runs, 15° ramps | 352 | 60 | 35 |
| Command runs, 25° ramps | 352 | 161 | 105 |
| Payloads, level ground | 480 | 24 | 19 |
| Motor delay, level ground | 240 | 6 | 23 |
| Pushes, level ground | 1392 | 31 | 32 |
| Braking, level ground | 175 | 0 | 0 |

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
