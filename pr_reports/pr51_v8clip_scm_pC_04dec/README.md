# PR #51 (`v8clip_scm_pC`): test report

Simulation only. 12423 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 12423 | 1509 | 1705 |
| Command runs, flat, grass, gravel | 1452 | 4 | 7 |
| Command runs, 15° ramps | 352 | 99 | 83 |
| Command runs, 25° ramps | 352 | 186 | 151 |
| Payloads, level ground | 480 | 27 | 24 |
| Motor delay, level ground | 240 | 8 | 33 |
| Pushes, level ground | 1392 | 99 | 128 |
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
