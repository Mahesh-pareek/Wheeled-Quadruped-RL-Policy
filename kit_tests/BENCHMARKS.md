# Benchmarks: IDH with retrained gate (IDH_newgate_v2) vs IDH, K, PR #14

Same tests as the original "where IDH did better" table, run on 16 Nov 2026 on the cluster (evaluation only).
`IDH_newgate_v2` = the IDH run's drivers, unchanged (same training, same rewards incl. the IDH dynamics penalty),
with PR #14's traction-gate classifiers retrained on IDH's own gait (`scripts/gate_fix.py`, round 2).

## Team dash: 27 runs each (9 seeds x 7.5 / 8.0 / 8.5 m/s, 5 ms physics, 1 % motor noise)

| | **IDH_newgate_v2** | IDH | K | PR #14 |
|---|---|---|---|---|
| Dashes passed | **27/27** | 27/27 | 27/27 | 27/27 |
| Self-collisions | 0 | 0 | 0 | 0 |
| 100 m at 7.5 m/s | 15.00 s | 15.32 | 15.28 | **14.81** |
| 100 m at 8.0 m/s | **14.13 s** | 15.30 | 15.23 | 14.16 |
| 100 m at 8.5 m/s | 17.04 s ⚠️ | 15.25 | 15.25 | **14.35** |
| 100 m, mean of all 27 | 15.39 s | 15.29 | 15.25 | **14.44** |
| Wheel clearance, median | **19.2 cm** | 17.9 | 17.3 | 17.5 |
| Wheel clearance, worst run | **18.3 cm** | 17.3 | 16.7 | 16.3 |
| Body tilt, worst run | 26.5° ⚠️ | **12.5°** | 14.2° | 23.9° |
| Body tilt, average of each run's worst | 16.5° | **11.4°** | 11.7° | 14.0° |

⚠️ At 8.5 m/s IDH's sprint driver produces brief tilt spikes (up to about 24-27°) that trip the gate's wobble guard;
the recovery driver then drives for 3 s at a 3 m/s cap. Wheels touch below 17.2 cm.

## Terrain suite: 27 cases (slopes, steps, stairs, rough ground)

Identical to IDH: these cases are commanded below 7 m/s, where the gate never uses the sprint driver.

| | **IDH_newgate_v2** | IDH | K | PR #14 |
|---|---|---|---|---|
| Cases passed | 26 | 26 | 26 | 26 |
| Falls | 0 | 0 | 0 | 0 |
| Failed case | wheel collision, 10 cm stairs | same | too slow | too slow |
| Worst body pitch (rad) | **0.158** | **0.158** | 0.355 | 0.383 |
| Poor-quality control steps | **45** | **45** | 85 | 89 |
| Speed error, rms (m/s) | **0.116** | **0.116** | 0.134 | 0.146 |
| Steadiness score (0-100) | **97.7** | **97.7** | 97.4 | 97.4 |
| Smoothness score (0-100) | **87.2** | **87.2** | 87.0 | 83.1 |
| Energy (J) | **617** | **617** | 622 | 684 |

## Surface suite: 14 cases (pavement, grass, low friction, ...)

| | **IDH_newgate_v2** | IDH | K | PR #14 |
|---|---|---|---|---|
| Cases passed | **7** | **7** | **7** | 5 |
| Falls | 0 | 0 | 0 | 0 |
| Overall control score (0-100) | 69.6 | **70.3** | 69.2 | 69.1 |
| Poor-quality control steps | 3702 | **3532** | 4110 | 3843 |
| Worst body pitch (rad) | 0.245 | **0.191** | 0.220 | 0.211 |
| Speed error, rms (m/s) | 1.71 | 1.70 | **1.59** | 1.74 |
| Energy (J) | 15,629 | 15,118 | 16,636 | **15,024** |

## Traction safety: 14 holdout tracks (friction 0.06-0.9, 0 / 5 kg, 8 m/s)

All four pass 14/14 with no falls or collisions. On slippery tracks (friction 0.06-0.25) IDH_newgate_v2 covers
54-92 m, the same as PR #14, so the retrained gate still holds the sprint driver back on low grip.

## Where the data is (cluster, `<run folder>/`)

- team: `analysis/rmaid/diagnose/team_newgate/` (new) and `analysis/rmaid/diagnose/team_more_seeds/` (IDH, K, PR #14)
- suites: `analysis/rmaid/diagnose/suites/<label>_{terrain,surface}_suite/metrics.json`
- safety: `analysis/rmaid/gatefix/safety/`, `analysis/rmaid/gatefix/safety_summary_v2.json`
- wheel clearance: `python3 -I scripts/wheel_clearance.py LABEL=<team folder> ...`
