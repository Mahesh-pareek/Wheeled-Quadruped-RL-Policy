# IDH on v5: results

Both policies were run on the same machine (Apple silicon, CPU MuJoCo), with the same tools and seeds:

- **v5** is speed bands v5's `final.pt` with the stage-17 gallop (before stage 18's low action std).
- **IDH** is the same tree with the IDH stage-17 gallop.

## 1. Realism back-test (`realism_backtest/`, the protocol in its README)

The settings are the organisers' physics (0.5 ms RK4), the bench leg curve, a Mahony attitude filter, the hardware
sensor noise, and 5 ms delays (`real`) or 10 + 5 ms delays (`hard`).

- `real.json` was run at seeds 42 and 7, with both presets.
- The other case files were run at seed 42, with both presets.
- `roll_over_17` was run with `real` only.

| Case file | Runs | v5 safe | IDH safe | v5 runs with roll over 17° | IDH runs with roll over 17° | Mean peak roll, v5 / IDH |
|---|---|---|---|---|---|---|
| `real` | 84 | 80 | **81** | 37 | **30** | 16.8° / **16.4°** |
| `yaw_lat` | 26 | 26 | 26 | 0 | 0 | **8.4°** / 8.8° |
| `slope_push` | 108 | 103 | **104** | 25 | **20** | 13.3° / **11.8°** |
| `mixed_types` | 82 | 55 | 55 | **29** | 30 | 19.5° / **18.4°** |
| `roll_over_17` | 10 | 10 | 10 | 6 | **5** | 19.0° / **18.4°** |
| **All** | **310** | **274** | **276** | **97** | **85** | |

**Which cases differ.** 14 cases are safe for only one of the two policies:

- **Safe only with IDH (8):**
  - marble dash, three times;
  - tussock dash, once;
  - lane change at 7 m/s, once;
  - 30° climb at 1 m/s, once;
  - 25° descent at 5 m/s, once;
  - 12 cm stairs at 1 m/s, once.
- **Safe only with v5 (6):**
  - marble dash, once;
  - grass full stop, once;
  - lane change at 7 m/s, once;
  - 30° climb at 1 m/s, once;
  - concave potholes at 6 m/s, once;
  - the pavement-to-gravel transition at 6 m/s, once.

The `mixed_types` rough patches and surface changes at 5–6 m/s fail for both policies, as the back-test's README notes
for every policy.

## 2. G2 (the 21-case `real.json` × realistic and hard sensing × seeds 42 and 7)

This is the same case list as above, run with the G2 driver.

| | real s42 | hard s42 | real s7 | hard s7 | Safe, all runs | Worst score | Mean score | Flat 100 m |
|---|---|---|---|---|---|---|---|---|
| v5 | 20 · 5.20 | 21 · 5.13 | 20 · 5.08 | 20 · 4.91 | 81/84 | **4.91** | 5.08 | **14.74 s** |
| IDH | 21 · 5.35 | 19 · 4.65 | 21 · 5.26 | 21 · 5.13 | **82/84** | 4.65 | **5.10** | 14.99 s |

Each cell gives the safe cases out of 21, then the score: the mean achieved speed in m/s, with unsafe cases counted
as 0.

## 3. DriveLab 100 m dashes

The worlds are flat, dry pitch, wet pitch, wet park, DriveLab grass and grass with holes. Each is run at 0 and 10 kg,
at 4, 5.5 and 7 m/s, and also at 8 m/s with 0 kg: 42 dashes per policy. DriveLab is deterministic, so each case runs
once.

| | v5 | IDH |
|---|---|---|
| Smooth worlds (35 dashes): finished | 35 | 35 |
| Smooth worlds: mean peak tilt | 12.4° | **11.2°** (lower in 20 dashes, higher in 7) |
| Smooth worlds: mean 100 m time | 26.83 s | **26.33 s** (faster in 24 dashes, slower in 7) |
| Grass with holes (7 dashes): finished | 3 | 3 |

On grass with holes the two policies fail in different cases:

- **IDH finishes where v5 flips:** 0 kg at 7 m/s, and 10 kg at 5.5 m/s.
- **IDH flips where v5 finishes:** 0 kg at 5.5 m/s, and 0 kg at 8 m/s.

## Reading

IDH gives a **small, consistent gain**:

- 2 more safe runs out of 310 in the realism back-test;
- 12 fewer runs with roll over 17° (97 to 85);
- lower peak roll in 4 of the 5 case files;
- about 1° less peak tilt, and 0.5 s faster per 100 m, on smooth ground.

It does **not** fix v5's weakness on grass with holes. Its worst G2 run is also lower than v5's (hard sensing, seed 42:
19 safe against 21).

## Not covered

- Each case was run at one seed, apart from `real.json` (2 seeds), so differences of one or two cases are within
  run-to-run noise.
- The arena (28 suites, 4,640 runs) was not re-run.
- Nothing was measured on the robot.
