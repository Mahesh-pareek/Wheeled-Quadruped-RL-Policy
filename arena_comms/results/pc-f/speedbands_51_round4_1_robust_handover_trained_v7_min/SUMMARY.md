# r51_robust, protocol v7 minimised (886 cases): minimal report (pc-f)

(Folder renamed under pc-a's naming rule; was `r51_robust_v7_min`.)

- **Build:** pc-e's r51_robust (comms 179b635), policy.pt sha256 `daa9d5895f9a02276d9d28e62d6096dfd976ae3ad4741c3b16c7d61151a12898`, run with the `deploy.yaml` next to it.
- **Cases:** pc-c's selection `zlib.crc32(str(id).encode()) % 12 == 0`: 886 cases, every block. Done: 886, case errors: 0.
- **Harness:** `drivelab/version-2` @ `934b065` (`cases.py` v7, mirrored braking), unmodified, seeds as in the protocol, CPU.
- **Report:** `evaluation/report.py` output only; open `report/index.html`. No `report_full.py`, no videos.
- **Counts:** tipped = `fell` set (as `report.py`); any fall = an E1 / E2 event; self-collision = E3. Tracking = steady-window
  mean forward speed on straight runs with no push or payload (A1 flat grid plus R-regime ground).

**What pc-f changed to run it (cases and harness settings unchanged):**
- Windows: `worker.py` needs fork; the same case list, claims and `run.run()` are driven through a Pool-initializer wrapper.
  `MUJOCO_GL=glfw`, `PYTHONUTF8=1` (`report_full.py` writes a non-cp1252 character), one math thread per worker.
- Memory: the r51 trees take 1.3-2 GB per worker, so 12 workers (not 18), recycled every 15 cases (`worker.py` uses 60).
  The first `r51_robust` attempt was stopped for low memory at 322 / 886; finished cases were kept, the rest re-run.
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
| **A3** all | 57 | 8 | 11 | 8 | 14.0 % |
| A3 straight | 16 | 0 | 1 | 1 | 0.0 % |
| A3 sideways | 13 | 0 | 0 | 0 | 0.0 % |
| A3 turn | 28 | 8 | 10 | 7 | 28.6 % |
| **B** all | 82 | 8 | 12 | 7 | 9.8 % |
| B straight | 27 | 0 | 1 | 1 | 0.0 % |
| B sideways | 26 | 0 | 3 | 0 | 0.0 % |
| B turn | 29 | 8 | 8 | 6 | 27.6 % |
| **C** all | 34 | 7 | 8 | 9 | 20.6 % |
| C straight | 12 | 1 | 1 | 1 | 8.3 % |
| C sideways | 10 | 1 | 1 | 2 | 10.0 % |
| C turn | 12 | 5 | 6 | 6 | 41.7 % |
| **Cs** all | 19 | 1 | 1 | 1 | 5.3 % |
| Cs straight | 8 | 0 | 0 | 0 | 0.0 % |
| Cs sideways | 7 | 0 | 0 | 0 | 0.0 % |
| Cs turn | 4 | 1 | 1 | 1 | 25.0 % |
| **D** all | 104 | 3 | 3 | 3 | 2.9 % |
| D shoves while moving | 70 | 3 | 3 | 3 | 4.3 % |
| D shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **E** all | 32 | 4 | 4 | 2 | 12.5 % |
| **El** all | 6 | 0 | 0 | 0 | 0.0 % |
| **F** all | 4 | 1 | 1 | 0 | 25.0 % |
| **G** all | 1 | 1 | 1 | 1 | 100.0 % |
| **H** all | 4 | 1 | 1 | 0 | 25.0 % |
| H straight | 2 | 0 | 0 | 0 | 0.0 % |
| H sideways | 1 | 1 | 1 | 0 | 100.0 % |
| H turn | 1 | 0 | 0 | 0 | 0.0 % |
| **I** all | 6 | 0 | 0 | 0 | 0.0 % |
| **J** all | 4 | 2 | 3 | 2 | 50.0 % |
| **K** all | 3 | 0 | 0 | 0 | 0.0 % |
| **L** all | 5 | 0 | 2 | 1 | 0.0 % |
| **M** all | 3 | 0 | 1 | 0 | 0.0 % |
| **N** all | 44 | 0 | 0 | 0 | 0.0 % |
| N straight | 1 | 0 | 0 | 0 | 0.0 % |
| N sideways | 6 | 0 | 0 | 0 | 0.0 % |
| N turn | 37 | 0 | 0 | 0 | 0.0 % |
| **O** all | 157 | 0 | 5 | 1 | 0.0 % |
| O straight | 7 | 0 | 1 | 0 | 0.0 % |
| O sideways | 13 | 0 | 0 | 0 | 0.0 % |
| O turn | 137 | 0 | 4 | 1 | 0.0 % |
| **P** all | 38 | 0 | 13 | 1 | 0.0 % |
| P sideways | 14 | 0 | 6 | 0 | 0.0 % |
| P turn | 24 | 0 | 7 | 1 | 0.0 % |
| **Q** all | 68 | 2 | 3 | 3 | 2.9 % |
| Q shoves while moving | 34 | 2 | 3 | 3 | 5.9 % |
| Q shoves standing | 34 | 0 | 0 | 0 | 0.0 % |
| **R** all | 87 | 0 | 11 | 1 | 0.0 % |
| R straight | 49 | 0 | 7 | 1 | 0.0 % |
| R sideways | 1 | 0 | 0 | 0 | 0.0 % |
| R turn | 37 | 0 | 4 | 0 | 0.0 % |
| R shoves while moving | 18 | 0 | 1 | 1 | 0.0 % |

Worst groups (>= 3 runs): block / terrain / payload / cmd -> tipped / fall of runs
- C r25_h000 P0 cmd [4.0, 0.0, 1.0]: 3 / 3 of 3  e.g. 'vx 4 vy 0 wz 1'
- Q r15_h180 P0 cmd [4.0, 0.0, 0.0]: 2 / 3 of 8  e.g. 'push 250N cruising vx 4'
- D flat P0 cmd [8.5, 0.0, 0.0]: 3 / 3 of 18  e.g. 'push 250N braking vx 8.5'
- R grass P0 cmd [6.5, 0.0, 0.0]: 0 / 1 of 4  e.g. 'regime brake 6.5 to -1'
- R flat P0 cmd [6.5, 0.0, 0.0]: 0 / 0 of 4  e.g. 'regime push 300N vx 6.5'
- D flat P0 cmd [0.0, 0.0, 0.0]: 0 / 0 of 21  e.g. 'push 300N cruising vx 0'
- D gravel P0 cmd [0.0, 0.0, 0.0]: 0 / 0 of 6  e.g. 'push 250N cruising vx 0'
- Q r15_h000 P0 cmd [4.0, 0.0, 0.0]: 0 / 0 of 10  e.g. 'push 250N cruising vx 4'

Tracking (straight, no push, no payload): cmd vx -> runs, mean achieved, mean |error|
- 3 m/s: 17 runs, achieved 2.71, |error| 0.88
- 4 m/s: 13 runs, achieved 3.07, |error| 1.27
- 5 m/s: 13 runs, achieved 2.39, |error| 2.61
- 6 m/s: 3 runs, achieved 3.12, |error| 2.88
- 7 m/s: 4 runs, achieved 3.62, |error| 3.38
