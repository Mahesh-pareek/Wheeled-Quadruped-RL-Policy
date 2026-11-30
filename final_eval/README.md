# Final-candidate evaluation (29 Nov 2026)

Evaluation of the four final-submission candidates, plus the optional stability alternative in PR #28:

| Tag | PR | Branch | Pinned commit |
|---|---|---|---|
| `pr35` | #35 omniswitch v1 | `omniswitch/version-1` | `f9b2a87` |
| `pr37` | #37 speed bands v3 | `speed-bands/version-3` | `3566375` (= `079e03c`, duplicate files removed) |
| `pr36` | #36 stride ensemble v1 | `stride-ensemble/version-1` | `7decf5a` |
| `pr28` | #28 speed bands v2 (default `submission/final.pt`) | `speed-bands/version-2` | `ce57ef0` |
| `pr28alt` | #28 stability alternative (`policy/alternatives/stride_stability_v1/01_policy/final.pt`) | same | same |

## Recommendation

1. **Submit the #28 stability alternative on 30 Nov.** It is the only candidate safe in all 84 suite cases (2 sensing presets × 2 seeds × 21 cases) and at every command delay tested, up to 15 ms.
2. **Before 3 Dec, try to recover #35's speed.** Fine-tune its sprint and baseline nets with random command and sensor delay of 5–15 ms during training (resume, as in the riskfix runs), then put the result through these same gates. If it passes, it replaces the stability alternative.

#35 is fastest by about 6 s over 100 m and fully safe with realistic sensing. It has less than 2.5 ms of delay margin beyond that, though, and the Raspberry Pi's inference time adds directly to the delay.

## Rebuilds and documents

Every candidate's `final.pt` was rebuilt from its pinned tree with action difference 0 (#36: `verify_ensemble` 9/9). #35 with its switch off matches PR #31 exactly.

For each candidate, `candidates/PR-NN/` holds:
- `RECONSTRUCTION_PROCEDURE.md`: training lineage, commands and checkpoint hashes;
- `FINAL_ARCHITECTURE.md`: graph, router, state, contract and hashes;
- `SOURCE_PIN.md`: the commit and snapshot hash.

`author_qa/` has the question sheets and each author's answers.

## G0: timing and export

Mac arm64, torch 2.13.0, 1 thread, `no_grad`, batch 1. 200 warm-up calls, then 3,000 timed stateful calls over a dash, brake, strafe, spin, moving strafe, reverse and turn. Two runs are in `results/g0/`. The machine was loaded, so maxima of 20–29 ms are OS jitter.

| Candidate | Parameters | p99 ms (run 1 / run 2) | ONNX export (TorchScript exporter, opset 20) | `reset()` restores a fresh load |
|---|---:|---|---|---|
| #35 | 2,601,462 | 0.98 / 1.23 | fails: `aten::searchsorted` (StandCalib) | yes |
| #35 without its 3 unused classifiers | 2,551,155 | 1.18 / 1.16 | fails: `aten::searchsorted` | yes (actions = #35) |
| #37 | 2,958,726 | 1.05 / 1.14 | fails: `prim::abs` | yes |
| #36 | 1,110,204 | 0.39 / 0.39 | fails: `prim::abs` | **no**, see below |
| #28 | 2,958,726 | 1.18 / 1.37 | fails: `prim::abs` | yes |
| #28 stability alternative | 3,673,254 | 1.75 / 1.79 | fails: `prim::abs` | yes |

- **No candidate exports to ONNX as it stands.** If the organisers' conversion goes through ONNX, every candidate fails. Ask them which runtime they use.
- **#36:** the forward expert's outer `reset()` leaves `core.r`, `core.theta`, `core.history` and `core.started` from the previous episode. That shifts actions by up to 2.41. A backfilled first observation clears it.
- **Pi 4 estimate:** at 5–10× the Mac's per-call time, p99 would be about 5–12 ms for #35, #37 and #28, and 9–18 ms for the stability alternative. This is an estimate; nothing was timed on a Pi.

## G2: safety on the 21-case suite

Settings:
- PR #32 back-tester (PR #22 `4cca37f` plus `--leg-curve bench`) at the organisers' physics: 0.5 ms RK4, impratio 100.
- Measured motor curve (`--leg-curve bench`), Mahony attitude estimate, hardware sensor noise, fall rule `either`.
- Suite `tools/real.json` (21 cases): full-stick 8.5 m/s dashes at 0 and 5 kg, grass, tussock, marble, wet patches, grip drop, 3 and 6 cm roots, 10 cm curb, ±5° slopes, a 5° cross slope, full stops and a 7 m/s lane change.
- `real`: 5 ms command delay, Mahony kp 0.5. `hard`: 10 ms command delay, 5 ms sensor delay, kp 1.0.

Each cell is safe cases out of 21 and score: mean achieved speed in m/s, with unsafe cases counted as 0.

| Candidate | real s42 | hard s42 | real s7 | hard s7 | Safe, all runs | Worst score | 100 m (flat dash, real) |
|---|---|---|---|---|---|---|---|
| #28 stability alternative | 21 · 4.82 | 21 · 4.73 | 21 · 4.94 | 21 · 4.70 | **84/84** | 4.70 | 19.50 s |
| #36 | 19 · 5.02 | 19 · 4.97 | 20 · 5.26 | 18 · 4.72 | 76/84 | **4.72** | 17.10 s |
| #35 | 21 · **6.07** | 19 · 4.33 | 21 · 5.87 | 15 · 3.61 | 76/84 | 3.61 | **13.43 s** |
| #28 | 18 · 4.42 | 16 · 3.09 | 19 · 4.51 | 18 · 3.49 | 71/84 | 3.09 | 17.71 s |
| #37 | 17 · 3.91 | 15 · 3.25 | 20 · 4.50 | 17 · 3.65 | 69/84 | 3.25 | 19.62 s |
| H2p1r3 (added 30 Nov, `candidates/H2p1r3/`) | 21 · 5.39 | 21 · 5.04 | 21 · 5.68 | 21 · 5.08 | **84/84** | **5.04** | 16.61 s |

- Every unsafe case is a leg-on-leg collision. The one fall in this report (tilt over 70°) is in the delay sweep below.
- **#35** is safe on realistic sensing. Under hard sensing it collides on marble (three dashes and the full stop), wet patches, the grip drop and the curb, with tilt up to 48°.
- **#36** collides at the 10 cm curb at 3 m/s on all four runs: a specific, repeatable weakness.
- **#28 and #37** fail on grass, tussock, marble, wet patches and slopes. This agrees with the #37 owner's view that v2 is the safer of the two.
- Every candidate drifts 8–31 m sideways over the flat dash, so drift is not used for ranking here.

The per-case data is in `results/g2/<tag>__<preset>_M1_s<seed>/summary.csv`, and `results/g2/readout.txt` has all runs.

## Rendering the unsafe cases

The per-step time series were not kept, so a video comes from re-running the case. `tools/render_unsafe.py` reads every `summary.csv`, cuts `real.json` down to that run's unsafe cases (44 across all runs; H2p1r3 and the #28 stability alternative have none), re-runs them through `g2.sh` with `--video`, and checks each re-run gives G2's verdict again (safety, fall time, failure reasons and peak tilt).

```bash
export P=<workspace>/pull_requests BT=<PR #32 arena/version-1 checkout> PY=<venv>/bin/python
python3 tools/render_unsafe.py --list              # every unsafe case, per run
python3 tools/render_unsafe.py pr35__hard pr36     # re-run and render: a run-name substring per filter
```

Videos land in `renders/<run>/cases/<case>/media/rollout.mp4` (ignored by git). Case seeds are `sha256(base_seed:scenario_id:trial)`, so the cut-down suite keeps G2's seeds. Checked on the Mac: #36's real seed-7 curb case re-ran with seed 272167837, the same self-collision and the same 8.80° tilt, in 8 s. A line reading `DIFFERS from G2` means the machine does not reproduce G2 bit for bit (the cluster container does not). On macOS the renderer needs a logged-in desktop Terminal.

## Why #35 fails under hard sensing: loop latency

The first test reruns #35's six seed-7 hard failures (`tools/fail6.json`), changing one setting at a time from realistic sensing:

| Change | Safe |
|---|---|
| Command delay 5 → 10 ms | 4/6 |
| Sensor delay 0 → 5 ms | 4/6 |
| Mahony kp 0.5 → 1.0 | 6/6 |

The second sweeps the command delay on the same six cases, seed 7:

| Command delay | #35 safe (worst tilt) | #28 stability alternative safe (worst tilt) |
|---|---|---|
| 5 ms | 6/6 (from G2) | 6/6 (from G2) |
| 7.5 ms | 5/6: **falls** on the marble dash at 2.8 s (70°) | 6/6 (24°) |
| 10 ms | 4/6 (35°) | 6/6 (11°) |
| 15 ms | 5/6 (45°) | 6/6 (12°) |

This sweep is one seed on six marble and wet cases: it shows the trend, not a full margin.

## Not done yet

- The extra-latency preset with the Pi's measured compute time added.
- The 5 ms physics check, since #37 and #28 were tuned in a 5 ms arena.
- The whiteboard scorecard (COT vs speed, erratic motion, body clearance, torque-speed scatter).
- Any timing on a real Raspberry Pi 4.

## Reproduce

```bash
export P=<workspace>/pull_requests          # PR-NN/source/tree, extracted from each pinned snapshot
export BT=<PR #32 arena/version-1 checkout> PY=<venv>/bin/python
tools/g2.sh real 42 pr35 pr37 pr36 pr28 pr28alt h2p1r3   # also: hard 42, real 7, hard 7
tools/ablate.sh 7 && tools/delay_sweep.sh 7
python3 tools/readout.py results/g2
$PY -s tools/g0_timing.py results/g0/run.json pr35=$P/PR-35/source/tree/submission/final.pt ...
$PY -s tools/build_final_v1.py $P/PR-35/source/tree <out dir>
$PY -s tools/reset_check.py $P/PR-36/source/tree/submission/final.pt
```

Each run writes about 270 MB. The scripts delete per-case time series over 1 MB except for the flat dashes, and only `summary.csv`, `summary.md` and `manifest.json` are committed. On one Mac, runs are deterministic. They are not bit-identical between the Mac and the cluster container.
