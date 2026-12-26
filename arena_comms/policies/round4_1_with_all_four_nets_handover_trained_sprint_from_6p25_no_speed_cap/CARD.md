# round4_1_with_all_four_nets_handover_trained_sprint_from_6p25_no_speed_cap: the round 5.1 build with the fast branch from 6.0 m/s and the sprint alone from 6.25 m/s, no speed cap

`submission/final.pt` of PR #56 (`speed-bands/version-9`, commit `feefd632b`). No network retrained.

| forward command | network |
|---|---|
| below 3.05 | slow networks |
| 3.05-4.75 | gallop |
| 4.75-5.5 | gallop recovery |
| 5.5-6.0 | gallop (to the fast branch at 6.0, back at 5.5) |
| 6.0-6.25 | Stride robust blended into Stride sprint |
| above 6.25 | Stride sprint (no cap; trained on -0.5 to 9.5 m/s) |

- **Moved down with the sprint:** recovery net from 6.0 m/s; learned tilt estimate over 6.0-6.25; heading hold up to
  6.125 m/s. The ramp guard is kept (`slope_cmd_max` 5.0).
- **Ported from PR #52:** `c5c7ec5`, `a258687` (second load detector; flag rate on this tree not measured), `c0d22fb`,
  `c131e36`.
- **Check:** identical to `round4_1_with_all_four_nets_handover_trained_sprint_band_6p5` (`1866f8d9…`) for forward
  commands up to 6.5 m/s (max action difference 0); differs only above.
- **Files:** `deploy.yaml` unchanged (wheel clip +-33). `policy.pt` sha256 `6b55a021705029c74ed3a39b240b43eb31c6f2ea2a87b8044d5d873c306943d3`. Not tested yet.
