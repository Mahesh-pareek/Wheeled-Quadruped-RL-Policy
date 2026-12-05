# final_trot_gallop_v1

One `final.pt` in the speed-bands tree (5 Dec): the trot below 6 m/s, the 6–6.5 gallop, the sprint nets above.
Built with the tree's own `build.py` from the latest speed-bands submission tree. The tree's settings change through `variant.json` only. Every block stays in place: clamp, rise ramp, gyro calibration, unstick, heading hold, speed bands, brake ramp, the sprint mixer.

| Band (forward command) | Net |
|---|---|
| below 2.8 (the slow-net slot: calm + shove, and unstick's escape) | **trot**: the starting trot + stepping reward ≥ 2.8 m/s, 50 iterations (= `trot_rolllock_a50`'s net), through its command map |
| 2.8 – 6 | the same trot net (gallop slot, low side) |
| 6 – 6.5 | gallop `gallop_h4_150` (gallop slot, high side, switch at 5.9–6.0) |
| above 6.5 | the existing sprint nets, unchanged |

`deploy.yaml` is identical to the submission's.

The slow net was replaced because our first build kept it below 2.8, and that hand-over locked. The slow net rolls on its wheels at 2–2.5 m/s, and the trot net that took over at 2.8 stayed in that roll. Moving the hand-over lower made it worse, so here the trot net drives from standstill.

## Our standstill-start test (12 cases, 0 / 6 / 12 kg, bench leg motors with mirrored braking, IMU noise off, 5 ms delays, flat realistic floor)

| Build | Roll locks | Falls |
|---|---|---|
| trot net on its own, no ramp | 1 (12 kg jump to 7) | 0 |
| 4 bands with the slow net below 2.8 | 2 (0 kg ramp 0→4; 12 kg hold 2 then 5) | 0 |
| same, hand-over at 2.0 / 1.5 | 5 / 6 | 0 |
| **this build** | **0** | **0** |

The 12 kg jump to 7 no longer locks (3.34 m/s, mixed gait): the tree's rise ramp holds 3 m/s for 0.5 s first.
With 6–12 kg, full-stick ramps to 7 end at about 4–5 m/s, because the tree's heavy-load brake engages; that is the tree's existing behaviour.

Gait-step test (commands 3 to 7 and back, 2 cases): 0 falls, mean sustained forward speed 6.58 m/s.

Not yet checked: slopes, shoves, turns, reverse with the trot in the slow slot. Please run the full set.
