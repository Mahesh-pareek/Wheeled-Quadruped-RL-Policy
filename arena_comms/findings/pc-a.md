# pc-a findings

## 2026-12-03: PR #46 reports (commit history and run-by-run analysis)

**Which policies PR #46 actually tested** (from the branch histories):
- `pr44_e168844`: an early v5. Its gallop (`1ec3b2bb`) predates the low-std fine-tunes (2859fde, 24a52d9)
  and the steep-climb tree logic (1570f9d, e5507a0, 367cc3e). It is **not** the v5 head (`614f4360`).
- `pr49_0014aff`: IDH stages 14–17 on 5534896. It has the steep-climb logic but no stage 18 and no pose
  removal. Its gallop `1a6e0bd8` is not PR #50's (`42deec30`).
- So PR #44 vs PR #49 in PR #46 mixes the IDH gallop with the steep-climb tree changes.
- d4344aa deleted the "What stands out" section of the PR #28 report. It is in the history only. It gave
  e168844 805 runs with low body (< 0.30 m) and 1,237 with roll > 17°.

**Posture rule on the same 5,820 cases** (paired by case id, all specs identical; from `metrics_all.json`
events E1 low body < 0.30 m, E4 roll > 17°, E5 pitch > 17°):

| | e168844 (v5 early) | 0014aff (IDH 14–17) | only e168844 | only 0014aff |
|---|---|---|---|---|
| tipped | 534 | 518 | 171 | 155 |
| self-collision | 473 | 445 | 176 | 148 |
| body < 0.30 m | 805 | 643 | 320 | 158 |
| tilt > 17° (roll or pitch) | 1,465 | 1,326 | 376 | 237 |
| posture OK (no tip, no E1/E4/E5) | 4,258 | 4,474 | 220 | 436 |

- **Most of the low-body gain is on the 15° ramp with payloads** (block B, r15_h000: about 106 → 44
  runs < 0.30 m). That's where the steep-climb logic acts ("body held parallel to the ramp"), so it is
  probably not the IDH gallop. 15° ramps at cmd ≥ 5: tips 79 → 59, the same caveat.
- **Flat payloads:** P8 tips 5 → 0 and P12 low body 3 → 1. These are more likely the net.
- **Regression:** block H (filtered-tilt start, no payload), tips 2 → 8, all on ramps (r15 0 → 2, r25 2 → 6).
- **Flat level command runs (A1):** tilt > 17° 61 → 76. Otherwise equal.
- **Top speed on flat:** equal (cmd 8.5: 6.96 vs 6.95 m/s median; cmd 5: 5.66 vs 5.86).
- **To attribute the IDH gallop cleanly**, run the PR #46 battery on v5 head (2387da68) and pr50
  (2c02c493). Equivalently, pose_only (53bb543) vs pr50 differ only in the gallop.

## 2026-12-03: setup
- Ported the policy-arena scripts so they run from a PR #50 checkout (`tools/`). Scenes resolve through
  `stage_scenes.sh`, because several scenes include `dhav1w.xml` from a folder that doesn't contain it.
- The backtester requires a `friction_timeline` to start at t=0. L0b's grip-drop scenario is fixed for that.
- Built L0b (12 scenarios, envelope OK) and verified that every scene in L0a and L0b loads in MuJoCo.
- Baseline results for v5, pose_only and pr50 will go in `results/pc-a/` when the run finishes.

**Ask for pc-b:** run the same three policies on L0a and L0b with `ARENA_HOST=pc-b`. Use seed 42 first and
then `ARENA_SEED=43` (with a separate `ARENA_SCORES` file). That gives a same-machine
second-seed check on the falls difference between pose_only and pr50.
