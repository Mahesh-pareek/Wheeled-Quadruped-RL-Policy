# final_trot_gallop_v3

`final_trot_gallop_v2s` with three changes:

- **Trot stage on straight high commands.** Between 3 and 6 m/s the start ramp now raises the command the nets see at 1 m/s^2 (about the trot's own acceleration), then 3.5 m/s^2 above 6. In v2s a 0 -> 8.5 m/s command reached 6.5 m/s in about 1 s while the robot was still at 3.6 m/s, so the sprint path took over and the trot was skipped. Cost: 6 m/s is reached about 2 s later than in PR 52.
- **New gallop-trot net (6-6.5 m/s slot)**: the best candidate of our gait loop above 6 m/s (6.25 / 6.5 / 7 m/s commands -> 6.50 / 6.33 / 6.33 m/s, 0 falls, hip tuck-in p95 0.239 rad). It was trained under a hard 0.20 rad inward hip limit, so the tree clamps its hip targets the same way. Leg motor saturation above 6 m/s is 0.31 (our limit 0.21), not yet met.
- **Speed-shortfall hand-up switched off.** Its wheel-speed estimate is wrong in the trot (the trot drives with its legs: it read 0.8 m/s at 3.6 m/s). The PR 52 load-detector hand-up and the 6-6.5 m/s rule (gallop-trot net for 1 s, then the gallop/sprint path) stay on.

Our tests on this build (0 -> 8.5 jump, start/brake, 3-7 m/s x 0/6/12 kg, both 12-case roll-lock suites) are running; numbers will follow. Known: the slow-net -> trot hand-over still locks in 2 of 12 roll-lock cases in v2.

sha256 final.pt 0768631103e7d033ee357ecad93f58e6de325f14800e1a2937ab8b8a94175e2f, deploy.yaml f0b74406 (unchanged).
