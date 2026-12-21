# Tilt estimator (`final_policy/nets/tilt_est.pt`)

The networks were trained on the true tilt. On the robot the tilt (projected gravity, `obs[36:54]`) comes from an IMU
attitude filter, and under acceleration that filter leans. On the realistic suite's flat 8.5 m/s dash the Mahony
estimate (kp 0.5) is off by 11.7° on average and 22° at most. The sprint net slows down when it sees that lean: 100 m
takes 19.25 s, against 14.48 s for the same policy given the true tilt.

`tilt_est.pt` is a small GRU (64 units, ~30k parameters). Each step it reads the newest 60-value observation frame,
which includes the filter's gravity, and adds a learned correction to that gravity. `TiltFix` in `final_policy/blocks.py`
runs it at the root of the tree every step. From a forward command of 7 m/s it blends the estimator's last six estimates
in place of the filter's, fully from 7.5 m/s, where the sprint net drives.

**Why only from 7 m/s.** The sprint net is where the filter's lean costs time. Below 7 m/s the estimate helps little on
the realistic suite, but it is a learned input the slower networks never trained with. In the arena (true tilt, side
shoves) the round-3 estimator at every speed added 95 unsafe runs on the simulator motors and 123 on the measured
curve; from 7 m/s it adds 18 and 10 (4,640 runs on each).

## Data
A back-tester at the organisers' physics (0.5 ms RK4), with:
- the bench leg-actuator curve;
- the hardware sensor-noise file;
- the realistic suite's randomisation (motor strength 0.85-1, friction 0.35-1.25, payload 0-5 kg, joint/gyro noise).

Each scenario is 25 s of random commands (`make_suites.py`): accelerate to 5-8.5 m/s, cruise, brake to a stop, reverse,
sideways and turning segments of 1.5-5 s each. The scenes are flat, uneven, rough, ±5/10° slopes, grass, gravel, dirt,
firm mud and dry sand, none of them in the realistic suite. Three sensing settings:

| sensing | attitude | delays |
|---|---|---|
| `real` | Mahony kp 0.5 | 5 ms action |
| `hard` | Mahony kp 1.0, 5 ms observation delay | 10 ms action |
| `truth` | true tilt | 5 ms action; the target equals the input, so the estimator learns to leave a correct tilt alone |
| `dtruth` | true tilt, the back-tester's default 5 ms physics, no sensor noise (the arena's conditions) | none |
| `dtruthb` | as `dtruth`, bench leg curve | none |
| `dreal` | Mahony kp 0.5 with the noise file, default physics, bench leg curve | 5 ms action |

Each episode keeps the 60-value frame the policy saw plus the true orientation (`compact.py` -> `ep.npz`).

- **Round 1 (440 episodes):** v4 without the fix (`v4_nofix`), plus 80 episodes with an attitude-filter-trained
  sprint net in place of v4's (`v4_attitude_sprint`) for more variety at speed.
- **Round 2 (444 episodes, DAgger):** v4 with the round-1 estimator in the loop (`v4_e0`). With a better tilt the
  policy drives faster and differently, so the estimator also has to work on the states it causes.
- **Round 3 (383 episodes, DAgger):** v4 with the round-2 estimator in the loop (`v4_e1`). Suites `707` have 0-3 body
  pushes of 150-450 N (mostly sideways), payloads up to 8 kg and 10 cm stairs, 15 s each (`make_suites.py ... pushes`);
  suites `808` are plain command timelines. Half of the batches run in the arena's conditions (`dtruth`, `dtruthb`), so
  the estimator sees true-tilt data from shoves and learns to pass it through.

`round1_suites.sh` and `DATA.tsv` (run with `run_parts.sh`) list every batch: policy, suite, seed and sensing.
1,267 episodes in all (1,175,659 policy steps). The data itself is not stored here; these commands regenerate it.

```
# from this folder, BT = a back-tester checkout with the organisers' physics
bash data_policies.sh            # the four data-generating policies (version 4 networks), into data_policies/
bash round1_suites.sh
bash run_parts.sh DATA.tsv data 8
```

The data was generated with version 4: its gallop (gallop chain stage 13), slow nets (`slow_net_sideways` stage 09 and
`final_policy/training/slow_shove_02_final`, hh400), robust and sprint nets (heading filter on the body-z gyro, time constant 4 s)
and tree settings (no gyro calibration, rise ramp, heading hold or torque clamp), with the estimator at every speed.
`data_policies.sh` re-exports those nets from their checkpoints and builds `v4_nofix`, `v4_attitude_sprint`, `v4_e0` and
`v4_e1` from this repository's `final_policy/` with version 4's settings; each matches the same policy built with version 4's
`final_policy/` and networks, max action difference 0 (`final_policy/eqcheck.py`, 2,650 steps).

## Training
`train.py`: loss 1 - cos(estimate, true gravity), on 300-step windows (6 s), batch 64, Adam 2e-3 with a cosine decay.
- Windows that start at an episode's first step are trained from step 0 (the start from standstill matters).
- Windows that start mid-episode skip their first 100 steps (cold GRU state).
- The correction head starts at zero, so an untrained estimator returns the filter's tilt.
- Validation is every fifth episode in sorted order.

| checkpoint | data | steps | validation (filter → estimate) | held-out realistic flat dash |
|---|---|---|---|---|
| `checkpoints/round1_e0.pt` | `r1_101_00`, `r1_101_01` (80 episodes) | 2,000 | 4.65° → 2.51° | 11.7° → 1.2° mean, 3.4° max |
| `checkpoints/round2_e1.pt` | rounds 1-2 (884 episodes) | 6,000 | 4.61° → 1.17° | 11.7° → 0.89° mean, 2.3° max |
| `checkpoints/round3_e2.pt` (shipped) | rounds 1-3 (1,267 episodes) | 8,000 | 3.84° → 0.91° | 11.7° → 0.63° mean, 2.4° max |

Round 3's validation set includes the true-tilt batches, so its filter error (3.84°) is lower than round 2's.

```
STEPS=8000 HOLD=<realistic flat-dash result folder> python -I train.py checkpoints/round3_e2.pt data
python -I export.py checkpoints/round3_e2.pt <file>     # then copied without debug members -> ../../final_policy/nets/tilt_est.pt
```

Training is not seeded, so a rerun gives a similar estimator, not the same file; the checkpoints are the ones exported.
The logs are next to them. The held-out dash was never trained on: the realistic suite's flat 8.5 dash, run with v4
under the filter. `evalest.py` scores a checkpoint on any back-tester result folder.

## Results (realistic suite: organisers' physics, bench leg curve, Mahony kp 0.5, sensor noise, 5 ms delays; seed 42)

| policy | safe | flat dash 100 m | flat best 2 s | in-loop tilt error (mean / max) |
|---|---|---|---|---|
| v4 without the fix | 18 / 21 | 19.25 s | 7.89 m/s | 11.7° / 22.0° (filter) |
| v4 + round-1 estimator | – | 16.30 s | 7.98 m/s | 4.7° / 14.5° |
| v4 + tilt fix | 21 / 21 | 14.96 s | 8.83 m/s | 1.1° / 2.9° |
| **v5 (shipped): tilt fix + gyro calibration + heading filters as trained** | **20 / 21** | **14.13 s** | **8.75 m/s** | – |
| v4 without the fix, true tilt | – | 14.48 s | 9.04 m/s | 0 |
| v4 + tilt fix, true tilt | – | 14.99 s | 8.89 m/s | 0.9° / 2.0° |
