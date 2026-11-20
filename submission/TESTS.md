# Tests: F2 router v3 + sprint9 ARS residual vs PR #17

Run 2026-11-20 with `sprint9/dash_score.py`, scoring backtester
(`python -m backtester`, MuJoCo RK4 5 ms, impratio 10, `--mode nominal` = 1 % motor noise), flat scene,
command vx 8.5 from standing, 30 s, `terminate_on_safety`. 100 m time = first time the base has moved 100 m
in x (from `analysis/timeseries_policy.csv`, `base_x`). Policy files: PR #17 `submission/final.pt` (base) and
this `final.pt` (md5 06e2a93f3262321286261a1998c4e4c4; gate 8.49-8.5, actions identical to the tested e5d7f763 build at cmd 8.5).

## Flat dash, 5 seeds

| seed | PR #17 best 2 s | PR #17 last 10 s | PR #17 100 m | **new best 2 s** | **new last 10 s** | **new 100 m** | new max tilt |
|---|---|---|---|---|---|---|---|
| 42 | 8.713 | 8.610 | 13.30 s | 8.864 | 8.850 | 13.12 s | 20.7° |
| 43 | 8.723 | 8.661 | 13.36 s | 8.866 | 8.834 | 13.16 s | 21.3° |
| 44 | 8.727 | 8.697 | 13.38 s | 8.857 | 8.842 | 13.24 s | 21.5° |
| 45 | 8.719 | 8.689 | 13.30 s | 8.849 | 8.835 | 13.16 s | 21.3° |
| 46 | 8.733 | 8.675 | 13.28 s | 8.854 | 8.822 | 13.14 s | 22.5° |
| **mean** | **8.723** | **8.666** | **13.32 s** | **8.858** | **8.837** | **13.16 s** | |

Falls 0/5 and safety pass 5/5 for both. PR #17 max tilt 22.2-23.7°.

## 5 kg payload dash, 3 seeds

| seed | PR #17 best 2 s | PR #17 100 m | **new best 2 s** | **new 100 m** |
|---|---|---|---|---|
| 42 | 6.868 | 17.86 s | 8.099 | 16.70 s |
| 43 | 7.021 | 16.78 s | 7.548 | 15.28 s |
| 44 | 6.996 | 16.44 s | 7.999 | 15.22 s |
| **mean** | **6.962** | **17.03 s** | **7.882** | **15.73 s** |

Falls 0/3, safety pass 3/3 for both.

## 10 kg payload dash, 3 seeds

| seed | PR #17 best 2 s | PR #17 last 10 s | PR #17 100 m | **new best 2 s** | **new last 10 s** | **new 100 m** |
|---|---|---|---|---|---|---|
| 42 | 5.776 | 5.766 | 18.66 s | 6.122 | 5.645 | 18.34 s |
| 43 | 5.767 | 5.760 | 19.70 s | 5.767 | 5.758 | 19.70 s |
| 44 | 5.777 | 5.770 | 19.74 s | 6.153 | 5.662 | 19.56 s |
| **mean** | **5.773** | **5.765** | **19.37 s** | **6.014** | **5.689** | **19.20 s** |

Falls 0/3, safety pass 3/3 for both.

## Arena (L0a-L4mid), yaw, lateral, pose

Not re-run: the residual's gate is exactly 0 for every command <= 7.5 m/s, so the action stream is bit-identical to
PR #17 there, and PR #17's arena results (its MODEL_CARD) apply unchanged. Not tested: cmd 8.5 combined with a yaw command.

## Other candidates from the same search (not shipped)

| | flat best 2 s mean | 5 kg best 2 s | 10 kg best 2 s | unsafe |
|---|---|---|---|---|
| ars1s | 8.838 | 7.837 | 5.896 | 0/11 |
| ars5L | 8.813 (one seed's last 10 s fell to 6.53) | 7.262 | 5.832 | 0/11 |

## Command sweep (gate fix, 2026-11-20 22:52)

The first build switched the residual on from cmd 7.5 (full at 8.0) and was slower than PR #17 at cmd 8.0 / 8.25.
The shipped build switches it on only at cmd >= 8.49 (full at 8.5). Same W; at cmd 8.5 its actions are identical
(max |diff| 0.0), so every cmd-8.5 and payload result above applies unchanged. Best 2 s, 5 seeds, 0 unsafe everywhere:

| cmd | PR #17 | old build (gate 7.5) | **shipped (gate 8.49)** |
|---|---|---|---|
| 7.5 | 7.645 | 7.645 | 7.645 (identical) |
| 8.0 | 8.167 | 7.472 | **8.167** (identical) |
| 8.25 | 8.451 | 7.392 | **8.451** (identical) |
| 8.4 | 8.706 | - | 8.706 (identical) |
| 8.45 | 8.701 | - | 8.701 (identical) |
| 8.48 | 8.710 | - | 8.710 (identical) |
| 8.5 | 8.723 | 8.858 | **8.858** |

## Versus PR #24 (IDH_newgate_v2, sha256 5941d3a8…), same scorer and seeds, 100 m from standing

| | this (cmd 8.5) | PR #24 cmd 8.5 | PR #24 cmd 8.0 (its best) |
|---|---|---|---|
| 100 m, 5 seeds | **13.16 s** | 17.00 s | 14.14 s |
| 5 kg / 10 kg 100 m (cmd 8.5) | **15.73 / 19.20 s** | 15.85 / 23.07 s | - |
