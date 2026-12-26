# Trot blend loop: fine-tune the trot net until it passes the 6-item checklist inside the r51 blend

**Goal (user, 5 Dec):** a trot net that hands over cleanly to the r51 tree's fast branch. Fix one checklist item at a time,
score every 100th iteration, and run up to 5 training runs at once on one GPU, in a loop.

**Start:** pc-b's `trot_rollbank_100` (raw checkpoint `model_100.pt`, sha256 `bcdaf3cd…`, with its recipe). It replaced
`trot_payload_299` at pc-b's request.

## The checklist (`loop/checklist.py`)

Each check runs pc-b's 8 cases (their `loop_cheap.json`) with the realism back-tester, set up exactly as pc-b's `card.sh`:
- bench leg curve with mirrored braking, organisers' physics, Mahony kp 0.5;
- IMU noise off, encoder noise on, 5 ms action delays, seed 42.

It scores them with pc-b's unchanged `score.py`, then adds:
- knee height, from forward kinematics on the logged joint angles, roll and pitch;
- self-collisions;
- wheel speed above 35 rad/s while the wheel is loaded;
- 2 hand-over cases on the blend.

| # | item | pass when |
|---|---|---|
| 1 | tracking | \|v − cmd\| ≤ 0.3 at 3 / 4 / 5 m/s (step test) |
| 2 | speed to 7 | trot ≥ 6.0 m/s at command 7 and 5 m/s within 5 s of a sudden 7. Blend: ≥ 6.5 m/s at 7, no fall, no dip > 0.5 m/s at the switches |
| 3 | no nose dive | \|pitch\| ≤ 10° at the starts and in the step test |
| 4 | motor use | leg saturation ≤ 15 % of steps; wheel > 35 rad/s in < 1 % of loaded wheel-steps |
| 5 | robustness | no falls, no rolling lock (8-15 s mean ≥ 4.5 m/s on every sudden 7), dips ≤ 0.5 m/s |
| 6 | knee clearance | lowest knee ≥ 0.10 m in every case that stays up, no self-collision |

**Scene caveat:** pc-b's cases name `zz_view_roll.xml`, which isn't shared. Ours use `scene_flat.xml`. On it,
`trot_payload_299` scores 3.38 / 5.00 / 5.69 at commands 3 / 4 / 5 and 5.97 at command 7; pc-b's numbers are 3.33 / 4.75 / 5.19
and 5.58.

## The blend (`loop/blend.py`)

The r51 tree's slow / gallop part, then the trot from 3.3 m/s (back at 3.0), then the r51 fast branch from 6.0 (back at 5.5),
with a 0.4 s cross-fade.
- **Switching:** bands follow the forward command ramped at 1.0 m/s/s, the trot's own rise limit. So a sudden 0 → 7 is
  driven by the trot from 3.3 to 6.0 before the sprint takes over. pc-b's `mk_band3b.py` switches on the raw command, so
  there the sprint started from standstill.
- **Brake hold:** the fast branch keeps control until the wheel rim is below 3.5 m/s.

## The loop (`loop/orchestrate.py`, stages in `loop/stages.py`)

For items 1 → 6:
1. Score the current best checkpoint; skip the item if it passes.
2. Start 5 variant runs from the current best, each with one knob family for that item. Each run uses the base recipe plus
   every accepted stage's knobs. They train up to 400 iterations, saving every 100.
3. Score each 100th checkpoint as it appears: the trot build and its blend.
4. Accept the first checkpoint that passes the item without failing an item that passed before, and stop the other runs.
   If none passes, take the best improvement without a regression, or keep the start.

Then the loop repeats over the items that still fail (2 cycles), and stops when all 6 pass. It is resumable:
- `WORK/loop/state.json`, `progress.md`, `evals/<checkpoint>/checklist.json`;
- `accepted/<n>_<item>_<variant>_<iter>/{model.pt,trot,blend}`.

## On the GPU machine

```bash
# copy pod bundle (bundle/, 150 MB, 681 files with SHA256SUMS) to the machine, then:
bash bundle/setup_pod.sh /workspace/trotloop     # installs, lays out, self-test (export == pc-b's build, blend builds)
bash bundle/run_loop.sh time                     # 5 runs x 30 iterations: iteration time with the GPU shared 5 ways
bash bundle/run_loop.sh start --envs 2048 --eval-workers 6
bash bundle/run_loop.sh status
bash bundle/run_loop.sh copyout                  # before the pod stops: everything + SHA256SUMS (pc-a's rule)
```
The copy back is rsync/scp of `WORK/copyout`, then the sha256 and file counts are compared with the pod's and posted
on PR 51 before the pod stops.

## Checked locally
- `trot_export.py` reproduces pc-b's builds exactly (max action difference 0): RT 100 → `trot_track_100_cmdramp_cap7`,
  `model_299` → `trot_payload_299_cmdramp_cap7`, rollbank `model_100` → `trot_rollbank_100_cmdramp_cap7`.
- The blend switches as described.
- Not run yet: the training side (needs the GPU).
