# PR #51 (`trot_locked_bk2999_wz`): test report

Simulation only. 2963 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 2963 | 543 | 588 |
| Command runs, flat, grass, gravel | 5 | 0 | 0 |
| Command runs, 15° ramps | 1 | 0 | 0 |
| Command runs, 25° ramps | 0 | 0 | 0 |
| Payloads, level ground | 480 | 199 | 214 |
| Motor delay, level ground | 4 | 0 | 0 |
| Pushes, level ground | 1152 | 72 | 86 |
| Braking, level ground | 175 | 2 | 1 |

## Wheel loop shape by speed, flat

![Wheel loop shape by speed, flat](report_full/gaitshape/flat_overlay.png)

## Gait, 4 m/s and above

![Gait, 4 m/s and above](report_full/gaitshape/flat_high.png)

## Runs tipped, terrain by commanded speed

![Runs tipped, terrain by commanded speed](report_full/fig/e_E2_tv.png)

## Torque against speed, all joints

![Torque against speed, all joints](report_full/fig/t_scatter_0.png)

`metrics_all.json` holds the numbers and events of every run.
