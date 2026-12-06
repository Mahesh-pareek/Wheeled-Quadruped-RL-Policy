# PR #51 (`v8clip_sI`): test report

Simulation only. 12423 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 12423 | 1474 | 1737 |
| Command runs, flat, grass, gravel | 1452 | 3 | 6 |
| Command runs, 15° ramps | 352 | 93 | 83 |
| Command runs, 25° ramps | 352 | 187 | 149 |
| Payloads, level ground | 480 | 19 | 15 |
| Motor delay, level ground | 240 | 9 | 36 |
| Pushes, level ground | 1392 | 96 | 121 |
| Braking, level ground | 175 | 2 | 1 |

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
