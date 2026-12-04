# PR #51 (`B3h_r41_tnh800_sGhh`): test report

Simulation only. 12423 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 12423 | 1710 | 1673 |
| Command runs, flat, grass, gravel | 1452 | 16 | 19 |
| Command runs, 15° ramps | 352 | 49 | 31 |
| Command runs, 25° ramps | 352 | 143 | 114 |
| Payloads, level ground | 480 | 55 | 51 |
| Motor delay, level ground | 240 | 4 | 18 |
| Pushes, level ground | 1392 | 154 | 163 |
| Braking, level ground | 175 | 0 | 1 |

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
