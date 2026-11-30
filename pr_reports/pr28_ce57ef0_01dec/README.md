# PR #28 (`ce57ef0`): test report

Simulation only. 5820 runs. GitHub shows HTML files as source code, so to read the full report get this folder onto a computer and open `OPEN_THIS_REPORT.html` in a browser.

| Set | Runs | Tipped over | Self-collision |
|---|---|---|---|
| All runs | 5820 | 381 | 495 |
| Command runs, flat, grass, gravel | 1452 | 0 | 0 |
| Command runs, 15° ramps | 352 | 15 | 22 |
| Command runs, 25° ramps | 352 | 101 | 85 |
| Payloads, level ground | 480 | 10 | 42 |
| Motor delay, level ground | 240 | 2 | 8 |
| Pushes, level ground | 1392 | 38 | 83 |
| Braking, level ground | 175 | 6 | 4 |

## What stands out

Reviewed against the run data; only some figures were checked by eye.

<ul>
<li><b>Level ground, command runs:</b> no tip-overs in 1,452 flat, grass and gravel runs.</li>
<li><b>Braking straight into reverse on flat:</b> 6 tip-overs, 4 of 5 runs from 4 m/s to -1 and 2 of 5 from 5 m/s to -1. PR #44 had none in its level braking runs.</li>
<li><b>Same 5,820 cases as PR #44 (<code>e168844</code>):</b> fewer runs tipped (381 against 534). Ramp command runs: 15° 15 against 54 of 352, 25° 101 against 155 of 352. 10 kg mounted forward and high on level ground: 0 against 16 of 60. Motor delay, all terrains: 34 against 62 of 480.</li>
<li><b>Worse than PR #44:</b> 350 N pushes on level ground tipped 33 against 21 of 240. The body went below 0.30 m in more runs (954 against 805; the median lowest height of these events without a tip-over was about 0.28 m). Self-collision 495 against 473 runs; roll beyond 17° 1,475 against 1,237 runs.</li>
<li><b>Speed:</b> after 6 s, command 8.5 on flat had reached 7.94 m/s (PR #44: 5.35). The flat 100 m dash, which ramps the command up, was slower: 16.9 s against 15.1 s. Straight up the 15° ramp it did not reach 100 m (89.8 m; PR #44 reached it in 39.8 s).</li>
<li><b>Braking after a 14 s run-up</b> (command 8.5 to 0, flat): from 7.85 m/s it stopped in about 4.7 m (PR #44: from 7.89 m/s in about 10.5 m).</li>
<li><b>Gait on flat, straight:</b> rolling up to 2 m/s, bound / gallop at 3 and 4, stepping at about 3.6 to 4 Hz above that. At 6 m/s and more the fixed naming rule says "trot", but the footfall pictures show the wheels landing one at a time, so judge from the pictures. The model card calls this network a transverse gallop.</li>
<li><b>Turning on flat:</b> median actual radius 1.06 of the intended one; 80 % of runs between 0.62 and 1.50 (PR #44: 0.95; 0.54 to 1.25).</li>
<li><b>Self-collision:</b> mostly a front calf against its own hip (front left 462 events, front right 342).</li>
</ul>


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
