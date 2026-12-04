# Rounds 4.1 and 3.2: PR 34 protocol and PR 38 suite

Open `OPEN_THIS_REPORT.html` from a downloaded copy. Simulation only; nothing was run on the robot.

| build | final.pt sha256 |
|---|---|
| round 3.2 | `47f57248ca05…` |
| round 4.1 | `59c136ea9ea1…` |

## PR 34 protocol (11,119 cases, mirrored braking, shoves up to 300 N: 10,495 runs)

| | PR 52 (c0d22fb) | round 3.2 | round 4.1 |
|---|---|---|---|
| tipped over | 614 | 629 | 497 |
| any fall event | 1240 | 1206 | 1030 |
| self-collision | 858 | 639 | 518 |
| over 35 rad/s, pooled / worst wheel (%) | 8.87 / 9.68 | 0.11 / 0.17 | 0.09 / 0.14 |

## PR 38 suite (84 cases)

| | PR 52 (727794e) | round 3.2 | round 4.1 |
|---|---|---|---|
| safe cases | 71 / 84 | 79 / 84 | 76 / 84 |

## Limits

- Neither round reaches commanded speeds between 4 and 7 m/s; part of their safety comes from moving more slowly.
- The protocol results are the first 11,119 cases of a 12,423-case run made by another team agent; the case fields were checked to match PR 34's `protocol_cases.csv`.
- The 84-case back-tester mirrors motor braking, so its numbers are not directly comparable with PR 38's own table.
- One run per case.

## Files

- `results/protocol_*.csv`: one row per protocol case.
- `results/suite84_*.csv`: the back-tester summaries.
