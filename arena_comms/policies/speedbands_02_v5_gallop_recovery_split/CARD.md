# split_gra (candidate, under test)
- rel2dec3 plus a command split in the gallop slot: a gallop-band recovery fine-tune of the gallop (disturbed starts at 4-7 m/s,
  150-300 N shoves with 0-0.08 s rise, tilt penalty from 12 deg, body floor 0.30 m, bench motors, 601 it) drives forward commands up
  to 5.75 m/s, the shipped gallop from 6.25 m/s, smoothstep blend between.
- policy.pt md5 1ac3efbee9dd6a5216c6f5fd3348c235 (2,583,542 parameters; +0.07 ms per step on a laptop inside the blend band only).
- Why: pc-b seed 42 (L1/L4mid/L5mid +v, S300 j0/r4/r8): the fine-tune alone cut falls at command 5-6 m/s from 63 to 15 but lost
  0.7 m/s at command 7; decel3 cuts 6-7 m/s falls 63 -> 26. Full arena, 300 N levels, gate and motor check running.
