# arena: the levels and scorer used to pick this policy

Terms (run, fall, unsafe, progress, clean -> fall, ...): see `submission/GLOSSARY.md`.

Run a level with the bundled backtester (repo root):
```
python -m backtester --policy submission/final.pt --deploy-cfg submission/deploy.yaml \
    --suite arena/levels/L1.suite.json --mode stress --seed 42 --out results/L1
python -I arena/scripts/arena_score.py <label> --vmax 8.5 results/L1    # one JSON line: falls, unsafe, pairs, speed
```
**Physics:** the levels pin `sim_timestep: 0.005`. The backtester's default `--physics organisers`
overrides that with the organisers' 0.5 ms / RK4 / impratio 100 solver. Every arena number recorded
before that change, including those in `submission/MODEL_CARD.md`, was measured at 5 ms / impratio 10.
Reproduce them with `--physics team`, and compare old and new results only under the same preset.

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
| L5mid | stability at 2-6 m/s with 5 kg: mid-speed shoves on flat and rubble (`mid_*`), start-step and brake tilt with no shoves (`tilt_*`, judged on pitch / tilt / falls), IMU-noise twins of five rows (`imu_*`), controls at 1.5 and 8.0 m/s (`ctrl_*`) (`L5mid_make.py` from L4mid) |
| L6 | cruise shoves 200 / 250 N at 3-5 m/s and 8 m/s (`cru_`, `ctrl_`), one 250 N shove early / mid / late in a 4 -> 0.8 and 6 -> 0.8 brake (`brk_`), 10 kg brakes to 0 (`b10_`), slow-speed yaw toggles and a 300-400 N shove ladder on the slow-to-fast seam (`slow_`), standing with 10 kg on low grip under shoves (`up_`), and report-only dashes with projected-gravity noise / tilt bias (`rep_`) (`L6_make.py` from L3 and `L6_brake10kg_probe.suite.json`) |
| L1v ... L6v | the same level with every run's supply voltage drawn from 0.85-1.0 (`voltage_scale`, `make_voltage.py`): stall torque and no-load speed scale together, the current cap does not |
| spd_flat, spd_top | unrandomized top-speed dashes (nominal) |
Scenes: `xterra_loco/mjlab/assets/dhav1w/xmls/arena_*.xml` and the backtester scenes next to them.

Files per level: `<level>.suite.json` is exactly what the backtester ran. `<level>.spec.json` is the readable source
(scene keys instead of paths), and `L2_make_spec.py`, `L3_make_spec.py` and `L4mid_make.py` regenerate the checked-in
L2 / L3 specs and the L4mid suite exactly. Turning a spec into a suite (generating its rubble scenes) used a tool that
is not in this repo; the generated scenes are, under the names the suites use.
`arena_score.py` lists runs that did not complete under `incomplete` instead of dropping them, and `--vmax` excludes a
run if any command in its timeline exceeds the limit.

## Running the whole arena

```
python -I arena/scripts/run_arena.py --label mypolicy    --policy-dir submission -j 16 --vmax 8.5
python -I arena/scripts/run_arena.py --label hw_mypolicy --policy-dir submission -j 16 --vmax 8.5 --leg-curve bench
python -I arena/scripts/arena_compare.py <reference label> mypolicy
```
`run_arena.py` runs the 14 stress levels (L0a_holdout, L0b_hard, L1-L3, L4mid, L5mid, L6 and their `v` twins) on
seeds 42 and 43 plus the two dashes: 2 x 2320 = 4640 stress runs. Each suite is split into one-scenario processes
(`-j` at a time) and merged back into `results/<label>/<suite>[_s43]/` as one backtester run would write it; it
resumes after an interruption, deletes the raw per-step CSVs of stress runs, scores each suite with
`arena_score.py` and appends the lines to `arena/scores.jsonl`. `arena_compare.py` totals falls, self-collisions,
unsafe runs, progress and worst-joint saturation over the stress suites all given labels share, and prints the
dashes and the stairs rows.

Two motor models, compared only among themselves:
- **normal** (default): the simulator's straight-line DC motor curve.
- **hardware-strength** (`--leg-curve bench`, labels `hw_*`): the leg joints use the bench-measured leg-actuator
  curve, which is much stronger at speed than the DC line: hip/thigh driving torque
  min(38.71, 53.34 - 0.9759 w - 0.04997 w^2) N.m, none above 24.3 rad/s; knee torque x2 at half the speed; braking
  side flat at the plateau (no bench data yet). Wheels keep the DC law. The curve is fixed: `actuator_scale` and
  `voltage_scale` still act on the wheels but not on it, which is how every recorded `hw_` result was produced.
  Evaluation only: `XT_ACT_CURVE=bench` in the environment sets the same default.

`run_arena.py` uses `--physics team` (5 ms, impratio 10) by default, the preset every recorded arena result was
measured with; `--physics organisers` runs the organisers' solver instead. Results differ slightly between machines
(the 8.5 m/s dashes most), so compare policies run on the same machine.
