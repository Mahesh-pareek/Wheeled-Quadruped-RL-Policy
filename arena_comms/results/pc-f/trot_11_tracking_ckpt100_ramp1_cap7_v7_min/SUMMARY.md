# rt100 (`trot_track_100_cmdramp_cap7`), protocol v7: minimal interim report (pc-f)

(Folder renamed under pc-a's naming rule; was `trot_track_100_cmdramp_cap7_v7_min`.)

**Interim:** built on the 2,670 cases finished at 07:00 IST, all from blocks **B, D, Q, R**, which were still running
(B 596 / 960, D 923 / 1,488, Q 473 / 768, R 678 / 1,127). The full 11,119-case run continues; the full report will be in
`../trot_track_100_cmdramp_cap7_v7/`. This folder is `evaluation/report.py` output only (open `report/index.html`), no
`report_full.py`, no videos.

- **Build:** comms `7e98bc0`, policy.pt sha256 `c1b3bbed2f21234ca0f268728876083090bbc96b5e7c8e12ce9e0c2ce59c840f`
- **Harness:** `drivelab/version-2` @ `934b065` (`cases.py` v7), seeds as in the protocol, CPU, 0 errors.
- **Counts:** tipped = `fell` set (as `report.py`); any fall = an E1 / E2 event; self-collision = E3.

## Blocks B, D, Q, R

| group | runs | tipped | any fall | self-collision | tipped share |
|---|---|---|---|---|---|
| **B** all | 596 | 43 | 45 | 55 | 7.2 % |
| B straight | 212 | 0 | 0 | 0 | 0.0 % |
| B sideways | 189 | 13 | 13 | 13 | 6.9 % |
| B turn | 195 | 30 | 32 | 42 | 15.4 % |
| **D** all | 923 | 4 | 5 | 3 | 0.4 % |
| D shoves while moving | 687 | 4 | 5 | 3 | 0.6 % |
| D shoves while trotting (gait = trot) | 65 | 0 | 0 | 0 | 0.0 % |
| D shoves standing | 236 | 0 | 0 | 0 | 0.0 % |
| **Q** all | 473 | 3 | 9 | 2 | 0.6 % |
| Q shoves while moving | 242 | 3 | 9 | 1 | 1.2 % |
| Q shoves standing | 231 | 0 | 0 | 1 | 0.0 % |
| **R** all | 678 | 9 | 20 | 12 | 1.3 % |
| R straight | 376 | 4 | 7 | 4 | 1.1 % |
| R sideways | 54 | 0 | 0 | 0 | 0.0 % |
| R turn | 248 | 5 | 13 | 8 | 2.0 % |
| R shoves while moving | 190 | 0 | 1 | 0 | 0.0 % |
| R shoves while trotting (gait = trot) | 177 | 0 | 0 | 0 | 0.0 % |

**Tracking (preliminary):** straight runs without push or payload in these blocks are R-regime runs (mostly grass /
gravel, some with a brake later). Steady-window mean speed: cmd 4 → 2.35, 5 → 2.94, 6 → 2.49, 7 → 2.38 m/s. On these
grounds the net often holds ~2.3-2.9 m/s instead of speeding up (the "rolling lock" pc-b described). The clean
flat-ground numbers (block A1) come with the full report.
