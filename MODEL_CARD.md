# handover-r51_v1_2318_04dec: round 5.1, hand-over training of the r41 nets

**Parent:** round 4.1 (`full_r41_clip33`, sha 59c136ea), iteration `wheelcap34_v1_2143_03dec`. Each net warm-starts from
its own r41 training checkpoint:

| net | r41 checkpoint (in wheelcap34_v1_2143_03dec/trees/...) | sha256 (16) | iterations | envs |
|---|---|---|---|---|
| gallop | gallop/logs/chain/wc34mr41_gallop_gallop/it17_a.pt | 006baf6f84f17357 | 601 | 4096 |
| gallop_lo | gallop/logs/chain/wc34mr41_gallop_gallop_lo/it17_a.pt | a0cf36dcb5868e6f | 601 | 4096 |
| stride_robust | stride/logs/.../2026-12-04_07-29-04_wc34r41_robust/model_600.pt | e8d4a83877d32811 | 601 | 1024 |
| stride_sprint | stride/logs/.../2026-12-04_07-58-31_wc34r41_sprint/model_800.pt | 6bac1bbecbacf18c | 801 | 1024 |

slow_calm, slow_shove and stride_recovery are not retrained (as in r41).

## Why
In r41, the switches between nets are abrupt (pc-c's report `pr51_pe_r41_clip33_04dec`, analysis 4 Dec):
- every switch is keyed on the commanded speed, but r41's nets stall at about 3-3.5 m/s, so each incoming net gets the
  robot far below its band and in another gait (trot 4.4 Hz → bound 3.4 Hz → 2.9 Hz → 3.5 Hz → sprint stride 1.57 m);
- the cross-fade (0.2 s) is shorter than one gait cycle;
- brakes and the recovery net switch at once (brakes from 8-8.5 m/s: nose-down median 12.3°, max 17°);
- the 5-frame action history in each net's input holds the previous net's actions;
- no net was trained on a hand-over.

## What changes against r41
Only one thing: the **hand-over layer** (`handover/handover.py`, installed by `handover/sitecustomize.py`; knobs XTHO_*).
With probability 0.4 per episode, a frozen r41 neighbour net drives first (1-3.5 s, or 0.5-1.5 s for the recovery net)
at a command in its own band. The command then moves into the learner's band (a step, or a 1.5-6 m/s² ramp), and the
applied action cross-fades from the neighbour to the learner over a random fade: 0.1-0.6 s, instant in 15 %. On the brake
paths the fade is instant in 50 % of hand-overs, otherwise 0.05-0.3 s. The simulator executes the blended action, so the
learner's action history, the action-rate terms and the dynamics see what the deployed tree produces.

| learner | neighbours (share) |
|---|---|
| gallop | slow_calm 2→3 then 3.2-4.25 (25 %); gallop_lo up (15 %) and down (10 %); sprint brake 7.5-8.5 → 3-6.5 (25 %); robust 7-7.5 → 5.75-6.5 (15 %); recovery hand-back (10 %) |
| gallop_lo | gallop from below 4.25 (50 %) and from above 5.75 (50 %) |
| robust | gallop 5.5-7 → 7-8 (50 %); sprint 7.5-8.5 → 7-7.5 (30 %); recovery hand-back (20 %) |
| sprint | robust 7-7.5 → 7.5-8.5 (40 %); gallop 6-7 → 7.5-8.5 (40 %); recovery hand-back (20 %) |

The neighbours are the r41 exports (`handover_nets/`, the recovery net from PR 52 727794e). Their 12 heading-filter inputs
are recomputed in batch. Checked against the exports (batch 1, 150 steps): action difference 0 for all six nets.

Everything else is round 4.1's recipe unchanged, except the gallop nets' starting exploration (std 0.3 instead of 0.4).
That keeps r41's gait while the nets learn the hand-overs.

Logged per iteration (tensorboard `Handover/*`): active share, terminations within 2 s of a switch per switch, and the
same rate per 2 s of driving without a hand-over, as a reference.

## Known limits
- The neighbours are frozen at r41. The four learners train in parallel, so each one learns hand-overs from the r41
  versions of its neighbours, not from their r51 versions.
- This doesn't fix r41's stall at cmd 4-7 (pc-c: fixed ~1.0 m stride). Hand-over states stay far from each net's band
  until it is fixed.
- slow_calm is not retrained, so the hand-back gallop → slow at 2.8 m/s isn't trained.

## Walltime
Timed in the debug queue at the real env count first (`MODE=time`), then each full run requests estimate × 1.2.
