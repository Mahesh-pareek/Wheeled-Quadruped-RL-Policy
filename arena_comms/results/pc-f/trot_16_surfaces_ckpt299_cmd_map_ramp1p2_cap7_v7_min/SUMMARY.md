# trot_surf299_map_r1.2, protocol v7 minimised (886 cases): minimal report (pc-f)

(Folder renamed under pc-a's naming rule; was `trot_surf299_map_r1.2_v7_min`.)

- **Build:** pc-b's starting trot `trot_surf299_map_r1.2` (Map(Cap 7(Slew 1.2(trot net))), wheel clip 33), policy.pt sha256 `8fa803edf6236f29e25fd4138717a1a1cef1d17f38d7bafd187d30ce90ca1c97`, run with the `deploy.yaml` next to it.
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
| **A1** all | 105 | 0 | 0 | 0 | 0.0 % |
| A1 straight | 3 | 0 | 0 | 0 | 0.0 % |
| A1 sideways | 7 | 0 | 0 | 0 | 0.0 % |
| A1 turn | 95 | 0 | 0 | 0 | 0.0 % |
| **A2** all | 23 | 0 | 0 | 0 | 0.0 % |
| A2 straight | 2 | 0 | 0 | 0 | 0.0 % |
| A2 sideways | 2 | 0 | 0 | 0 | 0.0 % |
| A2 turn | 19 | 0 | 0 | 0 | 0.0 % |
| **A3** all | 57 | 1 | 2 | 3 | 1.8 % |
| A3 straight | 16 | 0 | 0 | 0 | 0.0 % |
| A3 sideways | 13 | 0 | 1 | 1 | 0.0 % |
| A3 turn | 28 | 1 | 1 | 2 | 3.6 % |
| **B** all | 82 | 7 | 8 | 10 | 8.5 % |
| B straight | 27 | 0 | 0 | 0 | 0.0 % |
| B sideways | 26 | 1 | 1 | 1 | 3.8 % |
| B turn | 29 | 6 | 7 | 9 | 20.7 % |
| **C** all | 34 | 4 | 4 | 5 | 11.8 % |
| C straight | 12 | 0 | 0 | 0 | 0.0 % |
| C sideways | 10 | 0 | 0 | 1 | 0.0 % |
| C turn | 12 | 4 | 4 | 4 | 33.3 % |
| **Cs** all | 19 | 1 | 1 | 1 | 5.3 % |
| Cs straight | 8 | 0 | 0 | 0 | 0.0 % |
| Cs sideways | 7 | 0 | 0 | 0 | 0.0 % |
| Cs turn | 4 | 1 | 1 | 1 | 25.0 % |
| **D** all | 104 | 0 | 0 | 0 | 0.0 % |
| D shoves while moving | 70 | 0 | 0 | 0 | 0.0 % |
| D shoves while trotting (gait = trot) | 22 | 0 | 0 | 0 | 0.0 % |
| D shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **E** all | 32 | 1 | 1 | 1 | 3.1 % |
| **El** all | 6 | 0 | 0 | 0 | 0.0 % |
| **F** all | 4 | 0 | 0 | 0 | 0.0 % |
| **G** all | 1 | 0 | 0 | 0 | 0.0 % |
| **H** all | 4 | 0 | 0 | 0 | 0.0 % |
| H straight | 2 | 0 | 0 | 0 | 0.0 % |
| H sideways | 1 | 0 | 0 | 0 | 0.0 % |
| H turn | 1 | 0 | 0 | 0 | 0.0 % |
| **I** all | 6 | 0 | 0 | 0 | 0.0 % |
| **J** all | 4 | 0 | 0 | 0 | 0.0 % |
| **K** all | 3 | 0 | 0 | 0 | 0.0 % |
| **L** all | 5 | 1 | 1 | 1 | 20.0 % |
| **M** all | 3 | 0 | 0 | 0 | 0.0 % |
| **N** all | 44 | 0 | 0 | 0 | 0.0 % |
| N straight | 1 | 0 | 0 | 0 | 0.0 % |
| N sideways | 6 | 0 | 0 | 0 | 0.0 % |
| N turn | 37 | 0 | 0 | 0 | 0.0 % |
| **O** all | 157 | 0 | 0 | 1 | 0.0 % |
| O straight | 7 | 0 | 0 | 0 | 0.0 % |
| O sideways | 13 | 0 | 0 | 0 | 0.0 % |
| O turn | 137 | 0 | 0 | 1 | 0.0 % |
| **P** all | 38 | 5 | 5 | 2 | 13.2 % |
| P sideways | 14 | 3 | 3 | 1 | 21.4 % |
| P turn | 24 | 2 | 2 | 1 | 8.3 % |
| **Q** all | 68 | 5 | 5 | 4 | 7.4 % |
| Q shoves while moving | 34 | 5 | 5 | 4 | 14.7 % |
| Q shoves while trotting (gait = trot) | 6 | 0 | 0 | 0 | 0.0 % |
| Q shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **R** all | 87 | 3 | 4 | 2 | 3.4 % |
| R straight | 49 | 2 | 3 | 1 | 4.1 % |
| R sideways | 1 | 0 | 0 | 0 | 0.0 % |
| R turn | 37 | 1 | 1 | 1 | 2.7 % |
| R shoves while moving | 18 | 1 | 2 | 1 | 5.6 % |
| R shoves while trotting (gait = trot) | 17 | 0 | 1 | 0 | 0.0 % |

Worst groups (>= 3 runs): block / terrain / payload / cmd -> tipped / fall of runs
- C r25_h000 P0 cmd [4.0, 0.0, 1.0]: 3 / 3 of 3  e.g. 'vx 4 vy 0 wz 1'
- Q r15_h000 P0 cmd [4.0, 0.0, 0.0]: 3 / 3 of 10  e.g. 'push 300N cruising vx 4'
- Q r15_h180 P0 cmd [4.0, 0.0, 0.0]: 2 / 2 of 8  e.g. 'push 250N cruising vx 4'
- R flat P0 cmd [6.5, 0.0, 0.0]: 0 / 1 of 4  e.g. 'regime push 150N vx 6.5'
- D flat P0 cmd [8.5, 0.0, 0.0]: 0 / 0 of 18  e.g. 'push 250N cruising vx 8.5'
- E flat P0 cmd [4.0, 0.0, 0.0]: 0 / 0 of 3  e.g. 'brake 4 to -1'
- R grass P0 cmd [6.5, 0.0, 0.0]: 0 / 0 of 4  e.g. 'regime push 300N vx 6.5'
- D flat P0 cmd [4.0, 0.0, 0.0]: 0 / 0 of 15  e.g. 'push 250N braking vx 4'

Tracking (straight, no push, no payload): cmd vx -> runs, mean achieved, mean |error|
- 3 m/s: 18 runs, achieved 1.95, |error| 1.40
- 4 m/s: 14 runs, achieved 2.48, |error| 1.62
- 5 m/s: 13 runs, achieved 2.47, |error| 2.57
- 6 m/s: 3 runs, achieved 4.63, |error| 1.37
- 7 m/s: 5 runs, achieved 4.27, |error| 2.73
