# gallop_h4_150, protocol v7 minimised (886 cases): minimal report (pc-f)

(Folder renamed under pc-a's naming rule; was `gallop_h4_150_v7_min`.)

- **Build:** pc-b's gallop alone `gallop_h4_150` (Cap 7(Ramp 1.2(gallop net)), wheel clip 33; comms cf81af02), policy.pt sha256 `799d4ed506acc72d28454ee0899399a433ea22656af3ba603aa3ded53c975623`, run with the `deploy.yaml` next to it.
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
| **A3** all | 57 | 5 | 5 | 3 | 8.8 % |
| A3 straight | 16 | 0 | 0 | 1 | 0.0 % |
| A3 sideways | 13 | 1 | 1 | 0 | 7.7 % |
| A3 turn | 28 | 4 | 4 | 2 | 14.3 % |
| **B** all | 82 | 10 | 12 | 10 | 12.2 % |
| B straight | 27 | 0 | 0 | 0 | 0.0 % |
| B sideways | 26 | 1 | 3 | 1 | 3.8 % |
| B turn | 29 | 9 | 9 | 9 | 31.0 % |
| **C** all | 34 | 4 | 5 | 5 | 11.8 % |
| C straight | 12 | 0 | 0 | 0 | 0.0 % |
| C sideways | 10 | 0 | 1 | 1 | 0.0 % |
| C turn | 12 | 4 | 4 | 4 | 33.3 % |
| **Cs** all | 19 | 1 | 1 | 1 | 5.3 % |
| Cs straight | 8 | 0 | 0 | 0 | 0.0 % |
| Cs sideways | 7 | 0 | 0 | 0 | 0.0 % |
| Cs turn | 4 | 1 | 1 | 1 | 25.0 % |
| **D** all | 104 | 1 | 1 | 2 | 1.0 % |
| D shoves while moving | 70 | 1 | 1 | 2 | 1.4 % |
| D shoves while trotting (gait = trot) | 30 | 1 | 1 | 1 | 3.3 % |
| D shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **E** all | 32 | 0 | 0 | 1 | 0.0 % |
| **El** all | 6 | 0 | 0 | 0 | 0.0 % |
| **F** all | 4 | 1 | 1 | 1 | 25.0 % |
| **G** all | 1 | 0 | 0 | 0 | 0.0 % |
| **H** all | 4 | 0 | 0 | 0 | 0.0 % |
| H straight | 2 | 0 | 0 | 0 | 0.0 % |
| H sideways | 1 | 0 | 0 | 0 | 0.0 % |
| H turn | 1 | 0 | 0 | 0 | 0.0 % |
| **I** all | 6 | 0 | 0 | 0 | 0.0 % |
| **J** all | 4 | 0 | 0 | 0 | 0.0 % |
| **K** all | 3 | 0 | 0 | 0 | 0.0 % |
| **L** all | 5 | 0 | 1 | 0 | 0.0 % |
| **M** all | 3 | 0 | 1 | 0 | 0.0 % |
| **N** all | 44 | 0 | 0 | 0 | 0.0 % |
| N straight | 1 | 0 | 0 | 0 | 0.0 % |
| N sideways | 6 | 0 | 0 | 0 | 0.0 % |
| N turn | 37 | 0 | 0 | 0 | 0.0 % |
| **O** all | 157 | 0 | 0 | 1 | 0.0 % |
| O straight | 7 | 0 | 0 | 0 | 0.0 % |
| O sideways | 13 | 0 | 0 | 0 | 0.0 % |
| O turn | 137 | 0 | 0 | 1 | 0.0 % |
| **P** all | 38 | 1 | 9 | 1 | 2.6 % |
| P sideways | 14 | 0 | 3 | 0 | 0.0 % |
| P turn | 24 | 1 | 6 | 1 | 4.2 % |
| **Q** all | 68 | 5 | 9 | 5 | 7.4 % |
| Q shoves while moving | 34 | 5 | 9 | 5 | 14.7 % |
| Q shoves while trotting (gait = trot) | 13 | 0 | 0 | 0 | 0.0 % |
| Q shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **R** all | 87 | 1 | 11 | 4 | 1.1 % |
| R straight | 49 | 0 | 9 | 1 | 0.0 % |
| R sideways | 1 | 0 | 0 | 0 | 0.0 % |
| R turn | 37 | 1 | 2 | 3 | 2.7 % |
| R shoves while moving | 18 | 0 | 8 | 0 | 0.0 % |
| R shoves while trotting (gait = trot) | 2 | 0 | 0 | 0 | 0.0 % |

Worst groups (>= 3 runs): block / terrain / payload / cmd -> tipped / fall of runs
- C r25_h000 P0 cmd [4.0, 0.0, 1.0]: 3 / 3 of 3  e.g. 'vx 4 vy 0 wz 1'
- Q r15_h000 P0 cmd [4.0, 0.0, 0.0]: 4 / 4 of 10  e.g. 'push 300N cruising vx 4'
- Q gravel P0 cmd [4.0, 0.0, 0.0]: 1 / 2 of 9  e.g. 'push 250N cruising vx 4'
- D flat P0 cmd [8.5, 0.0, 0.0]: 1 / 1 of 18  e.g. 'push 250N accelerating vx 8.5'
- R flat P0 cmd [5.5, 0.0, 0.0]: 0 / 1 of 3  e.g. 'regime push 300N vx 5.5'
- R grass P0 cmd [6.5, 0.0, 0.0]: 0 / 1 of 4  e.g. 'regime brake 6.5 to -1'
- Q r15_h180 P0 cmd [4.0, 0.0, 0.0]: 0 / 2 of 8  e.g. 'push 300N cruising vx 4'
- R flat P0 cmd [6.5, 0.0, 0.0]: 0 / 1 of 4  e.g. 'regime push 300N vx 6.5'

Tracking (straight, no push, no payload): cmd vx -> runs, mean achieved, mean |error|
- 3 m/s: 18 runs, achieved 2.64, |error| 1.29
- 4 m/s: 14 runs, achieved 3.36, |error| 1.18
- 5 m/s: 13 runs, achieved 2.67, |error| 2.34
- 6 m/s: 3 runs, achieved 4.67, |error| 1.39
- 7 m/s: 5 runs, achieved 4.98, |error| 2.02
