# PR #51 (`v8clip_scm_sG`): test report

Simulation only. 12423 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 12423 | 1116 | 1312 |
| Command runs, flat, grass, gravel | 1452 | 0 | 3 |
| Command runs, 15° ramps | 352 | 61 | 49 |
| Command runs, 25° ramps | 352 | 178 | 127 |
| Payloads, level ground | 480 | 11 | 10 |
| Motor delay, level ground | 240 | 6 | 28 |
| Pushes, level ground | 1392 | 83 | 119 |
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
