# trot_rla50_rise

`trot_rolllock_a50` plus a start ramp (5 Dec): the same trot net, command map, cap 7, wheel clip ±33 and `deploy.yaml`.
The one addition is the speed-bands tree's own rise ramp as the outermost layer. A rising forward command below 3 m/s reaches the net at ≤ 2.5 m/s², holds 3 m/s for 0.5 s, then passes straight through. Commands above 3 m/s, falls and reverse are not slowed.

## Our standstill-start test (12 cases, 0 / 6 / 12 kg, bench leg motors with mirrored braking, IMU noise off, 5 ms delays, flat realistic floor)

| Start from standstill | `trot_rolllock_a50` | This build |
|---|---|---|
| 12 kg, jump straight to 7 | rolls at 2.4 m/s, never steps | **trots, 4.94 m/s** |
| 12 kg, stick pushed slowly 0 -> 7 over 7 s | trots, 5.74 | trots, 5.74 |
| 0 kg, jump straight to 7 | trots, 5.43 | trots, 5.23 |
| other 9 cases | all trot | all trot, within 0.15 m/s |
| Locks / falls | 1 / 0 | **0 / 0** |

Not yet checked: slopes, shoves, turns. Please run the full set.
