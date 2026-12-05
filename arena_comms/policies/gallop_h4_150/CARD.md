# gallop_h4_150

Gallop net for speeds above 6 m/s, from the trot -> bound -> gallop schedule work (5 Dec). Sent on its own, not blended with the trot.

- Built as Cap 7(Ramp 1.2(gallop net)), wheel clip ±33. Ramp: the net sees the forward command rise at most 1.2 m/s per second.
- Lineage: the starting trot (surface-mix trot, checkpoint 299) -> sprint-teacher stage (anchored to the team sprint net (stride_sprint_above_6p25) above 6.5 m/s,
  gait-phase reward) checkpoint 299 -> this stage: 30 % of training episodes start from recorded running-trot states at 5.4-6.4 m/s
  with forward commands 6.2-7.0. Checkpoint 150.

## Our gait test drive (bench leg motors with mirrored braking, IMU noise off, 5 ms delays)

| Command | 3 | 5 | 6 | 6.25 | 6.5 | 6.75 | 7 | back to 6 | back to 5 |
|---|---|---|---|---|---|---|---|---|---|
| Speed (m/s) | 1.63 | 4.10 | 6.03 | 6.19 | 6.15 | 6.18 | 5.50 | 4.56 | 3.92 |

- Gallop/bound above 6 (left/right lag ~0.1-0.2, flight phases); holds 6.0-6.2 m/s from command 6 to 6.75.
- Sudden 0 -> 7 from standstill: mean 4.59 m/s over 15 s. No falls in the drive.

## Known limits (not met yet)
- Leg motor saturation at commands above 6: 34 % of the time (worst joint; our target <= 21 %). At 6 and below: 15 %.
- Hip tuck-in p95 0.265 rad (target <= 0.20).
- Below 6 it does not trot like the starting trot (it is meant to run above 6 only).
- Wheel speed above 35 rad/s on the ground: 0.7 % of ground time.
