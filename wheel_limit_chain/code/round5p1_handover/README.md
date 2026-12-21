# Round 5.1: hand-over training of the round 4.1 networks

**Why.** In version 7 every switch between networks is keyed on the commanded speed, but the networks stall near
3-3.5 m/s, so each incoming network takes over far below its band and in another gait. The cross-fade (0.2 s) is shorter
than one gait cycle, brakes and the recovery net switch at once, and no network was ever trained on a hand-over.

**What changes against round 4.1.** Only the hand-over layer (`handover.py`, installed into the trainer by
`sitecustomize.py`, knobs `XTHO_*`):
- **Who drives first:** in 40 % of episodes a frozen round 4.1 neighbour network drives first (1-3.5 s, 0.5-1.5 s for the
  recovery net) at a command in its own band.
- **The switch:** the command then moves into the learner's band (a step, or a 1.5-6 m/s² ramp), and the applied action
  cross-fades from the neighbour to the learner over 0.1-0.6 s (instant in 15 %; on brake paths instant in 50 %).
- **What the learner sees:** the simulator executes the blended action, so the learner's action history and the
  action-rate terms see what the deployed tree produces.
- **Unchanged:** round 4.1's recipe, except that the gallop networks start from exploration std 0.3 (was 0.4).

| learner | neighbours (share of hand-over episodes) |
|---|---|
| gallop_3_to_6p5_ms | slow net 2 -> 3, then 3.2-4.25 (25 %); gallop recovery up (15 %) and down (10 %); sprint brake 7.5-8.5 -> 3-6.5 (25 %); robust 7-7.5 -> 5.75-6.5 (15 %); recovery hand-back (10 %) |
| gallop_recovery_4p75_to_5p5_ms | gallop from below 4.25 (50 %) and from above 5.75 (50 %) |
| stride_robust_above_7_ms | gallop 5.5-7 -> 7-8 (50 %); sprint 7.5-8.5 -> 7-7.5 (30 %); recovery hand-back (20 %) |
| stride_sprint_above_7p5_ms | robust 7-7.5 -> 7.5-8.5 (40 %); gallop 6-7 -> 7.5-8.5 (40 %); recovery hand-back (20 %) |

**How it was run.** One GPU (an A100), one network after another, 4096 environments for the gallops and 1024 for the
Stride networks, 601 iterations (sprint 801), each from its round 4.1 checkpoint:
```bash
python wheel_limit_chain/code/round5p1_handover/prepare_package.py /tmp/r51 && cd /tmp/r51
WORK=/tmp/r51/work bash scripts/run_round5p1.sh gallop full        # and gallop_lo, robust, sprint
```
- **Interruption:** `gallop_recovery_4p75_to_5p5_ms` was stopped at iteration 308 (time limit, while the GPU was shared
  with another job). It resumed from its checkpoint 300, keeping the iteration counter and optimizer state.
- **Code:** the training trees are version 7's (`../` (gallop_training, stride_training), rebuilt by `../../tools/build_tree.py`); the r51 runs used them
  unchanged, apart from an unused environment variable in two stage scripts.
- **Neighbours:** the frozen neighbours are version 7's `final_policy/nets`. `prepare_package.py` copies them under the names
  `handover.py` expects.

Checkpoints, run configs and training logs: `../../stages/<network>/4_round5p1_handover/`.
