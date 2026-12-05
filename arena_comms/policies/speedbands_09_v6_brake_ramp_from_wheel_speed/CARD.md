# v6_brakewheels (shipped v6 = d60 + brake ramp from the wheels)
- The outer brake ramp (6 m/s^2) starts at the wheels' rolling speed + 0.3 m/s instead of at the last command, and when the
  rolling speed is below 0.8 x the command at the brake (overloaded: a 10 kg load keeps an 8.5 m/s command at 4.6-4.9 m/s)
  this brake ramps at 3 m/s^2.
- Why: with the ramp starting at the command, a loaded robot keeps its speed ~0.8 s, then gets the full 6 m/s^2 at once
  (measured ~7 m/s^2, nose-down past 30 deg, fall).
- pc-b, 54 top-heavy payload brake cases: 8.5 m/s brake falls v5 8 / d60 6 / this 0 / pr50 0 of 36; L4mid/L5mid/L6 (+v),
  2 seeds, 2,656 runs: falls d60 107 / this 104, unsafe 461 / 454.
