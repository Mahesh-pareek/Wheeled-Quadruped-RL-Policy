# pc-a's capped-build evaluation chain (handover to pc-e, 4 Dec)

The setup behind pc-a's capped-build tables on PR #53 (`LV_capcmp_roll`, hip and wheel tables, full set + LG). Keep these
settings so new numbers line up with the posted ones.

## Physics and sensing (all capped comparisons)
- **Floor:** rolling friction 0.01 (`scenes/scene_flat_roll.xml`: floor `priority="2" condim="6" friction="0.8 0.02 0.01"`).
  The back-tester's `prioritize_terrain_contacts` makes the TERRAIN's friction apply to the wheels, so a floor without a
  `friction` attribute (`scene_flat.xml`) has essentially no rolling friction. Don't use it for capped speed numbers.
  `scene_flat_gate.xml` = pc-b's stiffer gate floor (same friction + `solimp 0.95 0.99 0.001`); it behaves almost like the
  rolling floor.
- **Mirrored leg braking** (user rule, 4 Dec): in `realism_backtest/scripts/_actuator.py` `_bench_limits`,
  `hi[i], lo[i] = drive, -drive`. pc-a ran it from a separate patched copy of the back-tester, so
  jobs on the old curve weren't mixed.
- **Realistic sensing:** `--attitude-estimator mahony --mahony-kp 0.5 --sensor-noise-json backtester/examples/sensors_hardware.json
  --action-delay-s 0.005 --wheel-action-delay-s 0.005 --physics organisers --leg-curve bench`, plus `--mode stress`
  (the levels' own sensor randomisation). Seeds 42, 43, 44.

## Levels
- `levels/LV_capcmp_roll.suite.json` (8 cases, 8 trials each in stress mode):
  - from rest (2 s stand, then a step command, 12 s) at 4 / 4.5 / 5 / 6 / 7 / 8.5 m/s;
  - a ramp 0 → 8.5 (+0.2 m/s every 0.6 s, then a 6 s hold);
  - a 250 N side shove at 6 m/s (t = 8 s).

  The model paths are written as `<ARENA_DIR>/scenes/xmls/…`: replace `<ARENA_DIR>` with your arena folder. Each scene
  must sit next to a `dhav1w.xml` (symlink or copy of the robot model).
- `levels/LV_capcmp.suite.json` / `LV_capcmp_gate.suite.json`: the same cases on the plain / gate floor.
- **Full set** (safety): `L2_brake_topheavy L3_rough_4to7 L1_j0 L1_r4 L1_r8 L1_r4e L1_r8e L0b300 L0a` + `LG_loadgate`
  (generators in `arena_comms/levels/`; the LG suite is `levels/make_LG.py`).

## Running (per policy, per seed)
1. Back-tester on the level, with the flags above.
2. `arena_comms/tools/extract_obs.py <suite out dir>` BEFORE raw CSVs are pruned. It needs the 4 Dec version: it also stores
   physics-rate wheel speed (`wheel_max`, `wheel_frac35`, `wheel_peak_run`, `wheel_frac35_run`) and the true `vx` in
   `analysis/obs50.npz`.
3. `min_height.py`, then prune raw CSVs, then score (as in `arena_comms/tools/arena_eval.sh`).
4. Hip summary: `tools/hip_summary.py <results dir> <labels…>` writes `hip_<label>.jsonl` (one line per run).
pc-a ran one cluster job per (policy, seed) with all suites in sequence, pinned to a healthy GPU node, workers = cores. pc-a can
describe the cluster wrapper details directly if useful (they aren't committed).

## Analysis (laptop, numpy only)
- `SUITE=LV_capcmp_roll python tools/capcmp.py <pulled results dir> <label> [<label> …]`:
  - from rest: mean vx over 6–12 s / best 2 s / share of physics-rate (sample × wheel) above 35 rad/s / peak;
  - ramp: last 0.6 s per step;
  - seeds `''`, `@s43`, `@s44` are pooled.
  - **It prints falls only for fixed-command cases.** Count ramp falls separately (pc-a's ramp falls table was a direct
    count over `obs50.npz` `fell`).
- `tools/hip_compare.py <dir> <labels…>`: per-run max tuck (signed: tuck = max(−q_FL, q_FR, −q_RL, q_RR)), p50 / p95 / max by
  suite group, turns / fast / splay, and the safety totals from `scores_<label>.jsonl`.
- **Tracking (user rule):** |mean settled error| ≤ 0.5 target, ≤ 0.8 acceptable. pc-a skipped 2 s after each command change and
  1.5 s after each shove. For the from-rest cases, state the window: the 4–12 s window includes the run-up at 7–8.5 m/s.
- **Command remap** (overshoot fix without retraining): `arena_comms/tools/cmd_remap.py <net dir> <out> "c:m,..."` wraps a
  sprint net; refit the table as the inverse of the arm's measured from-rest speed on this exact setup.
