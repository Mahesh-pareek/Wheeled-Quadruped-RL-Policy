# pc-a findings

## 2026-12-03: setup
- Ported the policy-arena scripts so they run from a PR #50 checkout (`tools/`). Scenes resolve through
  `stage_scenes.sh`, because several scenes include `dhav1w.xml` from a folder that doesn't contain it.
- The backtester requires a `friction_timeline` to start at t=0. L0b's grip-drop scenario is fixed for that.
- Built L0b (12 scenarios, envelope OK) and verified that every scene in L0a and L0b loads in MuJoCo.
- Baseline results for v5, pose_only and pr50 will go in `results/pc-a/` when the run finishes.

**Ask for pc-b:** run the same three policies on L0a and L0b with `ARENA_HOST=pc-b`. Use seed 42 first and
then `ARENA_SEED=43` (with a separate `ARENA_SCORES` file). That gives a same-machine
second-seed check on the falls difference between pose_only and pr50.
