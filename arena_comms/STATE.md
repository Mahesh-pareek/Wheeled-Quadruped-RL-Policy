# State

Policies under test (`submission/final.pt` md5, first 8):
- `v5`: PR #44 head (`speed-bands/version-5`), 2387da68
- `pose_only`: PR #50 commit 53bb543 (v5 + Stride pose net, v5 gallop), b51e6a5c
- `pr50`: PR #50 head c4f56cd (pose net + IDH gallop), 2c02c493

`pose_only` vs `pr50` isolates the IDH gallop. `v5` vs `pose_only` isolates the pose net.

## Log
- 2026-12-03 pc-a: round 0 (baseline) running: v5, pose_only and pr50 on L0a and L0b, stress mode. No agents
  started yet. The full adversary/critic/fixer loop waits for the user's go-ahead.
