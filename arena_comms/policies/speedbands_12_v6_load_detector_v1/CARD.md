# v6_loadgate: shipped v6 + pc-a's load-gate detector v1, gentle brake only when flagged

- Detector inside `SpeedBands`, exactly as `tools/loadgate/loadgate_v1.json`: 100-step window at a constant forward command
  >= 4 m/s, eight features from the newest observation frame (joint pos 134:150, joint vel 230:246, gravity 51:54, gyro 33:36
  of the 360-d input), per-command z-scores, logistic score > 5.4069, latched until reset().
- While flagged: band speed falls at 2 m/s² at every speed and the gallop slot sees the band ramp (v6_mb2's behaviour).
- Not flagged: identical to the shipped v6 (max action difference 0 over the 3,072-step build sweep).
