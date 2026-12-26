# round5_2_gallop_a, protocol v7 minimised (886 cases): minimal report (pc-f)

(Folder renamed under pc-a's naming rule; was `round5_2_gallop_a_v7_min`.)

- **Build:** pc-e's round 5.2 build `round5_2_gallop_a` (comms c275d1fad; r51 no-cap tree with new gallop + gallop_lo), policy.pt sha256 `f444b3e8f3d58e31aee2447a58a193a3390c3e16332be4370a24de45425ab6b4`, run with the `deploy.yaml` next to it.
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
| **A3** all | 57 | 12 | 13 | 10 | 21.1 % |
| A3 straight | 16 | 1 | 1 | 1 | 6.2 % |
| A3 sideways | 13 | 0 | 0 | 0 | 0.0 % |
| A3 turn | 28 | 11 | 12 | 9 | 39.3 % |
| **B** all | 82 | 10 | 15 | 9 | 12.2 % |
| B straight | 27 | 1 | 3 | 1 | 3.7 % |
| B sideways | 26 | 1 | 4 | 1 | 3.8 % |
| B turn | 29 | 8 | 8 | 7 | 27.6 % |
| **C** all | 34 | 8 | 9 | 10 | 23.5 % |
| C straight | 12 | 1 | 1 | 1 | 8.3 % |
| C sideways | 10 | 2 | 2 | 3 | 20.0 % |
| C turn | 12 | 5 | 6 | 6 | 41.7 % |
| **Cs** all | 19 | 1 | 1 | 1 | 5.3 % |
| Cs straight | 8 | 0 | 0 | 0 | 0.0 % |
| Cs sideways | 7 | 0 | 0 | 0 | 0.0 % |
| Cs turn | 4 | 1 | 1 | 1 | 25.0 % |
| **D** all | 104 | 3 | 5 | 3 | 2.9 % |
| D shoves while moving | 70 | 3 | 5 | 3 | 4.3 % |
| D shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **E** all | 32 | 4 | 4 | 3 | 12.5 % |
| **El** all | 6 | 0 | 0 | 0 | 0.0 % |
| **F** all | 4 | 1 | 1 | 1 | 25.0 % |
| **G** all | 1 | 1 | 1 | 1 | 100.0 % |
| **H** all | 4 | 0 | 0 | 1 | 0.0 % |
| H straight | 2 | 0 | 0 | 0 | 0.0 % |
| H sideways | 1 | 0 | 0 | 1 | 0.0 % |
| H turn | 1 | 0 | 0 | 0 | 0.0 % |
| **I** all | 6 | 0 | 0 | 0 | 0.0 % |
| **J** all | 4 | 2 | 2 | 2 | 50.0 % |
| **K** all | 3 | 0 | 0 | 0 | 0.0 % |
| **L** all | 5 | 0 | 2 | 1 | 0.0 % |
| **M** all | 3 | 0 | 1 | 1 | 0.0 % |
| **N** all | 44 | 0 | 1 | 0 | 0.0 % |
| N straight | 1 | 0 | 0 | 0 | 0.0 % |
| N sideways | 6 | 0 | 1 | 0 | 0.0 % |
| N turn | 37 | 0 | 0 | 0 | 0.0 % |
| **O** all | 157 | 0 | 4 | 0 | 0.0 % |
| O straight | 7 | 0 | 1 | 0 | 0.0 % |
| O sideways | 13 | 0 | 0 | 0 | 0.0 % |
| O turn | 137 | 0 | 3 | 0 | 0.0 % |
| **P** all | 38 | 1 | 11 | 1 | 2.6 % |
| P sideways | 14 | 1 | 6 | 0 | 7.1 % |
| P turn | 24 | 0 | 5 | 1 | 0.0 % |
| **Q** all | 68 | 5 | 6 | 7 | 7.4 % |
| Q shoves while moving | 34 | 5 | 6 | 7 | 14.7 % |
| Q shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **R** all | 87 | 1 | 6 | 2 | 1.1 % |
| R straight | 49 | 1 | 5 | 2 | 2.0 % |
| R sideways | 1 | 0 | 0 | 0 | 0.0 % |
| R turn | 37 | 0 | 1 | 0 | 0.0 % |
| R shoves while moving | 18 | 1 | 3 | 1 | 5.6 % |

Worst groups (>= 3 runs): block / terrain / payload / cmd -> tipped / fall of runs
- C r25_h000 P0 cmd [4.0, 0.0, 1.0]: 3 / 3 of 3  e.g. 'vx 4 vy 0 wz 1'
- Q r15_h180 P0 cmd [4.0, 0.0, 0.0]: 4 / 4 of 8  e.g. 'push 300N cruising vx 4'
- R flat P0 cmd [6.5, 0.0, 0.0]: 1 / 2 of 4  e.g. 'regime push 300N vx 6.5'
- Q grass P0 cmd [4.0, 0.0, 0.0]: 1 / 1 of 7  e.g. 'push 250N cruising vx 4'
- D flat P0 cmd [4.0, 0.0, 0.0]: 1 / 1 of 15  e.g. 'push 250N braking vx 4'
- D flat P0 cmd [8.5, 0.0, 0.0]: 1 / 3 of 18  e.g. 'push 150N cruising vx 8.5'
- D flat P0 cmd [-1.0, 0.0, 0.0]: 1 / 1 of 20  e.g. 'push 150N cruising vx -1'
- R grass P0 cmd [6.5, 0.0, 0.0]: 0 / 1 of 4  e.g. 'regime brake 6.5 to -1'

Tracking (straight, no push, no payload): cmd vx -> runs, mean achieved, mean |error|
- 3 m/s: 17 runs, achieved 2.66, |error| 0.93
- 4 m/s: 13 runs, achieved 3.37, |error| 1.15
- 5 m/s: 13 runs, achieved 2.21, |error| 2.79
- 6 m/s: 3 runs, achieved 3.54, |error| 2.46
- 7 m/s: 4 runs, achieved 5.86, |error| 1.14
