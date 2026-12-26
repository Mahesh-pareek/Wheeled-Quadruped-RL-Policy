# speedbands_75_h4h_only_mid_band_gallop_h4h_ckpt100_no_trot_no_direct_handup, protocol v7 minimised (886 cases): minimal report (pc-f)

- **Build:** pc-b's `speedbands_75_h4h_only_mid_band_gallop_h4h_ckpt100_no_trot_no_direct_handup` (comms aef3e4cb), policy.pt sha256 `5a45beedfa91aa5264ae4c57e23ef52185a390d56ce878b1995bef1ce8c9659a`, run with the `deploy.yaml` next to it.
- **Cases:** pc-c's selection `zlib.crc32(str(id).encode()) % 12 == 0`: 886 cases, every block. Done: 886, case errors: 0.
- **Harness:** `drivelab/version-2` @ `934b065` (`cases.py` v7, mirrored braking), unmodified, seeds as in the protocol, CPU.
- **Report:** `evaluation/report.py` output plus `metrics_all.json` (every case's numbers and events, as `report.py` writes it); open `report/index.html`. No `report_full.py`, no videos.
- **Counts:** tipped = `fell` set (as `report.py`); any fall = an E1 / E2 event; self-collision = E3. Tracking = steady-window
  mean forward speed on straight runs with no push or payload (A1 flat grid plus R-regime ground).

**What pc-f changed to run it (cases and harness settings unchanged):**
- Windows: `worker.py` needs fork; the same case list, claims and `run.run()` are driven through a Pool-initializer wrapper.
  `MUJOCO_GL=glfw`, `PYTHONUTF8=1` (`report_full.py` writes a non-cp1252 character), one math thread per worker.
- Memory: the r51 trees take 1.3-2 GB per worker, so fewer workers than rt100's 18: robust ran on 12 workers recycled every 15 cases;
  gallop and the combined build on 9 recycled every 8 cases; the no-speed-cap build on 6 recycled every 4 (`worker.py` uses 60). Runs stopped for memory (robust at 322 / 886, gallop
  at 430 / 886, the no-speed-cap build at 51 / 886 with 9 workers) kept every finished case; only the cases that were mid-run were run again.
- All 114 terrain worlds are built once before the workers start (two workers building the same v3 world at once can
  collide on Windows).

## Results

| group | runs | tipped | any fall | self-collision | tipped share |
|---|---|---|---|---|---|
| **A1** all | 105 | 1 | 1 | 0 | 1.0 % |
| A1 straight | 3 | 0 | 0 | 0 | 0.0 % |
| A1 sideways | 7 | 0 | 0 | 0 | 0.0 % |
| A1 turn | 95 | 1 | 1 | 0 | 1.1 % |
| **A2** all | 23 | 0 | 0 | 0 | 0.0 % |
| A2 straight | 2 | 0 | 0 | 0 | 0.0 % |
| A2 sideways | 2 | 0 | 0 | 0 | 0.0 % |
| A2 turn | 19 | 0 | 0 | 0 | 0.0 % |
| **A3** all | 57 | 13 | 14 | 12 | 22.8 % |
| A3 straight | 16 | 3 | 3 | 4 | 18.8 % |
| A3 sideways | 13 | 2 | 2 | 1 | 15.4 % |
| A3 turn | 28 | 8 | 9 | 7 | 28.6 % |
| **B** all | 82 | 15 | 19 | 13 | 18.3 % |
| B straight | 27 | 2 | 2 | 2 | 7.4 % |
| B sideways | 26 | 5 | 8 | 4 | 19.2 % |
| B turn | 29 | 8 | 9 | 7 | 27.6 % |
| **C** all | 34 | 10 | 11 | 5 | 29.4 % |
| C straight | 12 | 2 | 2 | 2 | 16.7 % |
| C sideways | 10 | 3 | 3 | 2 | 30.0 % |
| C turn | 12 | 5 | 6 | 1 | 41.7 % |
| **Cs** all | 19 | 3 | 3 | 2 | 15.8 % |
| Cs straight | 8 | 1 | 1 | 1 | 12.5 % |
| Cs sideways | 7 | 1 | 1 | 1 | 14.3 % |
| Cs turn | 4 | 1 | 1 | 0 | 25.0 % |
| **D** all | 104 | 0 | 1 | 0 | 0.0 % |
| D shoves while moving | 70 | 0 | 1 | 0 | 0.0 % |
| D shoves while trotting (gait = trot) | 25 | 0 | 0 | 0 | 0.0 % |
| D shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **E** all | 32 | 3 | 3 | 2 | 9.4 % |
| **El** all | 6 | 0 | 0 | 0 | 0.0 % |
| **F** all | 4 | 2 | 2 | 1 | 50.0 % |
| **G** all | 1 | 1 | 1 | 1 | 100.0 % |
| **H** all | 4 | 0 | 0 | 1 | 0.0 % |
| H straight | 2 | 0 | 0 | 0 | 0.0 % |
| H sideways | 1 | 0 | 0 | 1 | 0.0 % |
| H turn | 1 | 0 | 0 | 0 | 0.0 % |
| **I** all | 6 | 0 | 0 | 0 | 0.0 % |
| **J** all | 4 | 0 | 0 | 0 | 0.0 % |
| **K** all | 3 | 0 | 0 | 0 | 0.0 % |
| **L** all | 5 | 2 | 3 | 0 | 40.0 % |
| **M** all | 3 | 0 | 1 | 1 | 0.0 % |
| **N** all | 44 | 0 | 0 | 0 | 0.0 % |
| N straight | 1 | 0 | 0 | 0 | 0.0 % |
| N sideways | 6 | 0 | 0 | 0 | 0.0 % |
| N turn | 37 | 0 | 0 | 0 | 0.0 % |
| **O** all | 157 | 0 | 1 | 0 | 0.0 % |
| O straight | 7 | 0 | 0 | 0 | 0.0 % |
| O sideways | 13 | 0 | 0 | 0 | 0.0 % |
| O turn | 137 | 0 | 1 | 0 | 0.0 % |
| **P** all | 38 | 3 | 6 | 5 | 7.9 % |
| P sideways | 14 | 2 | 3 | 3 | 14.3 % |
| P turn | 24 | 1 | 3 | 2 | 4.2 % |
| **Q** all | 68 | 4 | 7 | 6 | 5.9 % |
| Q shoves while moving | 34 | 4 | 7 | 6 | 11.8 % |
| Q shoves while trotting (gait = trot) | 16 | 0 | 0 | 0 | 0.0 % |
| Q shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **R** all | 87 | 7 | 16 | 8 | 8.0 % |
| R straight | 49 | 7 | 16 | 8 | 14.3 % |
| R sideways | 1 | 0 | 0 | 0 | 0.0 % |
| R turn | 37 | 0 | 0 | 0 | 0.0 % |
| R shoves while moving | 18 | 2 | 10 | 5 | 11.1 % |
| R shoves while trotting (gait = trot) | 2 | 0 | 0 | 0 | 0.0 % |

Worst groups (>= 3 runs): block / terrain / payload / cmd -> tipped / fall of runs
- C r25_h000 P0 cmd [4.0, 0.0, 1.0]: 3 / 3 of 3  e.g. 'vx 4 vy 0 wz 1'
- R flat P0 cmd [5.5, 0.0, 0.0]: 2 / 3 of 3  e.g. 'regime brake 5.5 to 0'
- Q r15_h000 P0 cmd [4.0, 0.0, 0.0]: 4 / 4 of 10  e.g. 'push 300N cruising vx 4'
- R flat P0 cmd [6.5, 0.0, 0.0]: 0 / 2 of 4  e.g. 'regime push 300N vx 6.5'
- R grass P0 cmd [6.5, 0.0, 0.0]: 0 / 1 of 4  e.g. 'regime sensor delay 10 ms vx 6.5'
- Q grass P0 cmd [4.0, 0.0, 0.0]: 0 / 1 of 7  e.g. 'push 250N cruising vx 4'
- Q r15_h180 P0 cmd [4.0, 0.0, 0.0]: 0 / 1 of 8  e.g. 'push 250N cruising vx 4'
- Q gravel P0 cmd [4.0, 0.0, 0.0]: 0 / 1 of 9  e.g. 'push 200N cruising vx 4'

Tracking (straight, no push, no payload): cmd vx -> runs, mean achieved, mean |error|
- 3 m/s: 17 runs, achieved 2.63, |error| 1.25
- 4 m/s: 12 runs, achieved 4.12, |error| 1.06
- 5 m/s: 12 runs, achieved 2.79, |error| 2.21
- 6 m/s: 2 runs, achieved 6.20, |error| 0.20
- 7 m/s: 4 runs, achieved 5.30, |error| 1.70
