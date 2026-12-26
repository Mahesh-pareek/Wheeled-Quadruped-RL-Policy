# r52: r51 with a retrained gallop net (best available; below our own target)

- `policy.pt` sha256 `851c7bffba393745...` (TorchScript, stateful, 50 Hz); `deploy.yaml` is r51's, unchanged.
- Parent: r51 (`6b55a021705029c7...`). **Only the gallop net (3.05-4.75 and 5.5-6.0 m/s) is replaced.** Every other net, including gallop recovery (4.75-5.5), is r51's.
- Gallop net: r51 gallop -> r52 stage-1 arm a (601 it x 4096 envs) -> retry arm r (601 it x 4096 envs; checkpoint sha256 `008cdb268a748bfe...`).
- Wheel speed clip 33 rad/s. No stage-2 hand-over round was run.

## Straight-speed test
Back-tester, organisers' physics, bench leg curve, 5 ms delays, seed 42, 13 s hold. Mean forward speed, m/s:

| command | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|
| r51 | 2.72 | 3.10 | 2.56 | 3.37 | 5.00 |
| r52 | 2.72 | 3.42 | 2.56 | 3.71 | 4.99 |

No falls. Average gain over commands 4, 5, 6 is +0.22 m/s, below the +0.3 we had set as the minimum.
Command 5 is unchanged (served by r51's recovery net). Its retrained version was dropped: 2.07 m/s against 2.56.

## Not verified
- No safety suite has been run on this build yet (21-case or 886-case).
- Pushes, payload, low grip and turning are not tested for the new net.
- Until the 886-case result is in, treat r51 as the safer choice.
