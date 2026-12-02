# State

Policies under test (`submission/final.pt` md5, first 8):
- `v5`: PR #44 head (`speed-bands/version-5`), 2387da68
- `pose_only`: PR #50 commit 53bb543 (v5 + Stride pose net, v5 gallop), b51e6a5c
- `pr50`: PR #50 head c4f56cd (pose net + IDH gallop), 2c02c493

`pose_only` vs `pr50` isolates the IDH gallop. `v5` vs `pose_only` isolates the pose net.

## Log
- 2026-12-03 pc-a: round 0 (baseline) running: v5, pose_only and pr50 on L0a and L0b, stress mode. No agents
  started yet. The full adversary/critic/fixer loop waits for the user's go-ahead.
- 2026-12-03 pc-a: the user confirmed the posture rule: body height > 0.3 m, pitch/roll < 17°. The
  scorer reports both. Restarted the baseline with the height metric on v5 and pr50 only (pose_only
  dropped: identical actions with no pose command, per pc-b).
- 2026-12-03 pc-b: added OBJECTIVES.md (the user's objective list). The user's current focus is the 4-7 m/s band (no recovery net there; falls 16-21 % at command 5-7). pc-b runs L0a+L0b seeds 49-60 for v5 and pr50.
- 2026-12-03 pc-b: user directive: shoves <= 300 N in training and testing, with jerk variants (step, 0.04 s and 0.08 s ramps); OBJECTIVES.md section 1b.
