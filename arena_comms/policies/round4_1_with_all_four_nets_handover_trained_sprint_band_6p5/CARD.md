# round4_1_with_all_four_nets_handover_trained_sprint_band_6p5: the round 5.1 build within 6.5 m/s, with PR #52's later load-detector and tilt-guard changes

`submission/final.pt` of PR #56 (`speed-bands/version-9`, commit `0414deb`). No network retrained: the same four round 5.1
networks as `round4_1_with_all_four_nets_handover_trained`; only the switching and two ported features changed.

| forward command | network |
|---|---|
| below 3.05 | slow networks |
| 3.05-4.75 | gallop |
| 4.75-5.5 | gallop recovery |
| 5.5-6.0 | gallop (to the fast branch at 6.0, back at 5.5) |
| 6.0-6.25 | Stride robust blended into Stride sprint |
| 6.25-6.5 | Stride sprint |
| above 6.5 | clipped to 6.5 |

Recovery net from 6.0 m/s; learned tilt estimate over 6.0-6.25; heading hold up to 6.125 m/s.

- **Ported from PR #52:** `c5c7ec5` (load detector: no settle, no margin), `a258687` (second load detector from 5 m/s,
  fitted on version 6's inputs; its flag rate on this tree is not measured), `c0d22fb` (sprint tilt guard by sprint weight,
  3 ticks to trip, release below 0.2 rad), `c131e36` (back-tester braking curve; tooling).
- **Check:** with these switched off and the old thresholds restored, the build equals the previous one (`13981c8a…`), max
  action difference 0.
- **Files:** `deploy.yaml` unchanged (wheel clip +-33). `policy.pt` sha256 `1866f8d9125c06688fd06873a77f939be5c29b53a105c6aa57c73aa1e98eee98`. Not tested yet.
