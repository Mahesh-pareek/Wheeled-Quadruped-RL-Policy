# arena: the levels and scorer used to pick this policy

Terms (run, fall, unsafe, progress, clean -> fall, ...): see [`docs/GLOSSARY.md`](../../docs/GLOSSARY.md).

Run a level with the back-tester, from `testers/backtester/`:
```
python -m backtester --policy ../../submission/final.pt --deploy-cfg ../../submission/deploy.yaml \
    --suite ../../multi_net_policy_training/testing_arena/levels/L1.suite.json --mode stress --seed 42 --out results/L1
python -I ../../multi_net_policy_training/testing_arena/scripts/arena_score.py <label> --vmax 8.5 results/L1    # one JSON line: falls, unsafe, pairs, speed
```
Rules used: compare policies only on results from the same machine; seeds 42 and 43; a difference of <= 4 safety
events per 120 runs is a tie unless repeated on the second seed; reject a candidate if per-case clean->fall exceeds
fall->clean on both seeds; runs commanded above a policy's deploy vx limit are excluded from its totals.

| level | content |
|---|---|
| L0a_holdout | backtester full_holdout, stress (27 scenarios x 8) |
| L0b_hard | ~10 cm dense rubble (phone-controller hard scene) + flat 8 m/s |
| L1 | rubble seeds, payloads, pushes, weak motors, low grip |
| L2 | router seams: commands crossing 0.3-0.8, shoves at the hand-over, braking hand-overs |
| L3 | speed changes / sprint lock-up / switch-point seams / rubble entry at speed |
| L4mid | router seams at 4-6 m/s: cruise 3-7 with 300 N shoves, steps / brakes / toggles / ramp across the band, hard terrain (`L4mid_make.py`); used as a veto. The three `mid_hard_*` runs travel 20-40 m over rubble that ends at ±14.8 m, so they carry `coverage_bounds_m` (added after the model card's runs; leaving the rubble is a mission failure, falls and self-collisions count as before) |
| spd_flat, spd_top | unrandomized top-speed dashes (nominal) |
Scenes: the arena's own rubble scenes are in `testing_arena/scenes/` (`hard0`, `hard3`, `dense5`, `vhard10run25`; each
includes the robot model from the repository's `xterra_loco/mjlab/assets/dhav1w/xmls/`). The levels also use the
back-tester's standard scenes (flat, stairs, surfaces, slopes), kept in that `xmls/` folder; the back-tester's flat floor is
`scene_flat_backtester.xml` there, because the organisers' `scene_flat.xml` is a different file. Scene paths in the suites
are relative to `testers/backtester/`, where the back-tester resolves them: run `python -m backtester` from there.

Files per level: `<level>.suite.json` is exactly what the backtester ran. `<level>.spec.json` is the readable source
(scene keys instead of paths), and `L2_make_spec.py`, `L3_make_spec.py` and `L4mid_make.py` regenerate the checked-in
L2 / L3 specs and the L4mid suite exactly. Turning a spec into a suite (generating its rubble scenes) used a tool that
is not in this repo; the generated scenes are, under the names the suites use.
`arena_score.py` lists runs that did not complete under `incomplete` instead of dropping them, and `--vmax` excludes a
run if any command in its timeline exceeds the limit.
