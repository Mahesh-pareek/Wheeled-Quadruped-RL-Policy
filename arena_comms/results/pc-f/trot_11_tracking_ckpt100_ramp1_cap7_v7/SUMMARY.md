# rt100 (`trot_track_100_cmdramp_cap7`), protocol v7, full run: pc-f notes

(Folder renamed under pc-a's naming rule; was `trot_track_100_cmdramp_cap7_v7`.)

- **Build:** comms `7e98bc0`, policy.pt sha256 `c1b3bbed2f21234ca0f268728876083090bbc96b5e7c8e12ce9e0c2ce59c840f`, with its `deploy.yaml`.
- **Cases:** all 11,119 of protocol v7 (`drivelab/version-2` @ `934b065`), seeds as in the protocol, CPU.
- **Report:** built with the unmodified `934b065` scripts in the standard order (`clips.py`, `report.py`, `report_full.py`,
  `build_final.py`, `package.py`) and unpacked here as `package.py` lays it out. Open `OPEN_THIS_REPORT.html`.
  `README.md` follows the earlier `pr_reports` READMEs (title, results table, four figures). These notes are the only extra file.

**What pc-f changed to run it (cases, harness and report scripts unchanged):**
- Windows: `worker.py` needs fork; the same case list, claims and `run.run()` are driven through a Pool-initializer wrapper.
  `MUJOCO_GL=glfw`, `PYTHONUTF8=1` (`report_full.py` writes a non-cp1252 character), one math thread per worker.
- The report build was stopped once for low memory while rendering clips (12 workers); it was re-run with 5 clip workers and 4 report workers. Finished clips were kept (`clips.py` skips clips that already have their `info.json`).
- The run was paused several times for other builds (r51 and r4x minimised runs); every finished case was kept and only
  cases that were mid-run were run again. One case (id 7458) first hit a Windows file collision while two workers built the
  same terrain world; since then all 114 worlds are built once before the workers start, and that case was re-run.

## Blocks (tipped / any fall / self-collision)

| group | runs | tipped | any fall | self-collision | tipped share |
|---|---|---|---|---|---|
| **A1** all | 1092 | 0 | 0 | 0 | 0.0 % |
| A1 straight | 52 | 0 | 0 | 0 | 0.0 % |
| A1 sideways | 104 | 0 | 0 | 0 | 0.0 % |
| A1 turn | 936 | 0 | 0 | 0 | 0.0 % |
| **A2** all | 360 | 0 | 0 | 0 | 0.0 % |
| A2 straight | 24 | 0 | 0 | 0 | 0.0 % |
| A2 sideways | 48 | 0 | 0 | 0 | 0.0 % |
| A2 turn | 288 | 0 | 0 | 0 | 0.0 % |
| **A3** all | 704 | 35 | 64 | 70 | 5.0 % |
| A3 straight | 192 | 3 | 7 | 10 | 1.6 % |
| A3 sideways | 128 | 1 | 3 | 6 | 0.8 % |
| A3 turn | 384 | 31 | 54 | 54 | 8.1 % |
| **B** all | 960 | 75 | 81 | 93 | 7.8 % |
| B straight | 320 | 0 | 0 | 0 | 0.0 % |
| B sideways | 320 | 19 | 21 | 19 | 5.9 % |
| B turn | 320 | 56 | 60 | 74 | 17.5 % |
| **C** all | 480 | 19 | 24 | 25 | 4.0 % |
| C straight | 160 | 0 | 0 | 0 | 0.0 % |
| C sideways | 160 | 3 | 3 | 4 | 1.9 % |
| C turn | 160 | 16 | 21 | 21 | 10.0 % |
| **Cs** all | 180 | 2 | 5 | 5 | 1.1 % |
| Cs straight | 60 | 0 | 0 | 0 | 0.0 % |
| Cs sideways | 60 | 0 | 0 | 0 | 0.0 % |
| Cs turn | 60 | 2 | 5 | 5 | 3.3 % |
| **D** all | 1488 | 4 | 7 | 4 | 0.3 % |
| D shoves while moving | 1104 | 4 | 7 | 4 | 0.4 % |
| D shoves while trotting (gait = trot) | 111 | 0 | 0 | 0 | 0.0 % |
| D shoves standing | 384 | 0 | 0 | 0 | 0.0 % |
| **E** all | 391 | 2 | 15 | 22 | 0.5 % |
| **El** all | 56 | 0 | 0 | 0 | 0.0 % |
| **F** all | 30 | 0 | 1 | 1 | 0.0 % |
| **G** all | 19 | 3 | 3 | 3 | 15.8 % |
| **H** all | 60 | 2 | 2 | 2 | 3.3 % |
| H straight | 20 | 0 | 0 | 0 | 0.0 % |
| H sideways | 20 | 0 | 0 | 0 | 0.0 % |
| H turn | 20 | 2 | 2 | 2 | 10.0 % |
| **I** all | 84 | 0 | 20 | 14 | 0.0 % |
| I straight | 60 | 0 | 0 | 0 | 0.0 % |
| I turn | 24 | 0 | 20 | 14 | 0.0 % |
| **J** all | 24 | 1 | 1 | 1 | 4.2 % |
| **K** all | 36 | 0 | 0 | 0 | 0.0 % |
| **L** all | 65 | 3 | 8 | 3 | 4.6 % |
| **M** all | 33 | 0 | 0 | 0 | 0.0 % |
| **N** all | 546 | 0 | 0 | 0 | 0.0 % |
| N straight | 26 | 0 | 0 | 0 | 0.0 % |
| N sideways | 52 | 0 | 0 | 0 | 0.0 % |
| N turn | 468 | 0 | 0 | 0 | 0.0 % |
| **O** all | 2184 | 0 | 0 | 1 | 0.0 % |
| O straight | 104 | 0 | 0 | 0 | 0.0 % |
| O sideways | 208 | 0 | 0 | 0 | 0.0 % |
| O turn | 1872 | 0 | 0 | 1 | 0.0 % |
| **P** all | 432 | 14 | 53 | 27 | 3.2 % |
| P sideways | 144 | 7 | 23 | 16 | 4.9 % |
| P turn | 288 | 7 | 30 | 11 | 2.4 % |
| **Q** all | 768 | 8 | 14 | 9 | 1.0 % |
| Q shoves while moving | 384 | 8 | 14 | 5 | 2.1 % |
| Q shoves standing | 384 | 0 | 0 | 4 | 0.0 % |
| **R** all | 1127 | 14 | 30 | 19 | 1.2 % |
| R straight | 651 | 4 | 10 | 4 | 0.6 % |
| R sideways | 84 | 0 | 0 | 0 | 0.0 % |
| R turn | 392 | 10 | 20 | 15 | 2.6 % |
| R shoves while moving | 336 | 0 | 4 | 0 | 0.0 % |
| R shoves while trotting (gait = trot) | 312 | 0 | 0 | 0 | 0.0 % |

Worst groups (>= 3 runs): block / terrain / payload / cmd -> tipped / fall of runs
- C r25_h000 P0 cmd [4.0, 0.0, 1.0]: 7 / 8 of 8  e.g. 'vx 4 vy 0 wz 1'
- C r25_h000 P0 cmd [8.5, 0.0, 1.0]: 6 / 8 of 8  e.g. 'vx 8.5 vy 0 wz 1'
- Cs r25_h000 P0 cmd [8.5, 0.0, 1.0]: 1 / 3 of 3  e.g. 'vx 8.5 vy 0 wz 1'
- Cs r25_h000 P0 cmd [4.0, 0.0, 1.0]: 1 / 2 of 3  e.g. 'vx 4 vy 0 wz 1'
- C r15_h000 P0 cmd [8.5, 0.0, 1.0]: 2 / 2 of 8  e.g. 'vx 8.5 vy 0 wz 1'
- C r25_h000 P0 cmd [4.0, 0.5, 0.0]: 1 / 1 of 8  e.g. 'vx 4 vy 0.5 wz 0'
- C r25_h000 P0 cmd [8.5, 0.5, 0.0]: 1 / 1 of 8  e.g. 'vx 8.5 vy 0.5 wz 0'
- C r25_h000 P0 cmd [-1.0, 0.5, 0.0]: 1 / 1 of 8  e.g. 'vx -1 vy 0.5 wz 0'

Tracking (straight, no push, no payload): cmd vx -> runs, mean achieved, mean |error|
- 3 m/s: 151 runs, achieved 2.20, |error| 1.21
- 4 m/s: 139 runs, achieved 2.39, |error| 1.76
- 5 m/s: 197 runs, achieved 2.45, |error| 2.63
- 6 m/s: 102 runs, achieved 2.57, |error| 3.43
- 7 m/s: 103 runs, achieved 2.50, |error| 4.50
