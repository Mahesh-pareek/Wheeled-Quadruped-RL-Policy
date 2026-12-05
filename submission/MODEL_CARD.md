# Model card: speed bands v10, trot and gallop in the middle band (`final.pt`)

Build name: `speedbands_74_trot_gallop_trot_19_roll_lock_fix_ckpt50_gallop_h4h_ckpt100_no_direct_handup`.

Version 9's tree with its middle speed band driven by two new networks: a **trot** from 2.8 to 6 m/s and a **gallop**
from 6 m/s. Below 2.8 m/s the slow networks drive as in version 9; above 6.5 m/s the robot is handed to version 9's
Stride sprint branch. The switching rules are version 9's blocks with new options; every new number is in
`final_policy/trot_gallop.json`, which `final_policy/tree.py` reads as its defaults. With that file emptied to `{}` the tree is
version 9 again.

## How it drives

```
forward command / speed                     network that drives
-------------------------------------------------------------------------------------------------------------
below 2.8 m/s (back below 2.6) ............ slow networks (version 9): slow_rolling_below_3_ms, shove net under shoves
2.8 - 6.5 m/s (back below 6.25) ........... middle band, split by forward command:
   command below 5.9 ...................... trot  (trot_2p8_to_6_ms; command map, below)
   command from 6.0 ....................... gallop (gallop_6_to_6p5_ms), 0.2 s crossfade between them
above 6.5 m/s ............................. Stride branch (version 9): robust 6.0-6.25 blended into the sprint above
                                            6.25 (stride_sprint_above_6p25_ms), recovery net under the sprint guard
reverse, pose commands .................... Stride branch, as in version 9
```

- **Trot command map** (the trot was trained to overshoot slightly; this keeps its speed on the command): command 0, 1, 2,
  3, 4, 5, 6 m/s reaches the trot as 0, 0.79, 1.66, 2.48, 3.26, 4.10, 6.0 m/s (linear in between).
- **Start ramp** (`rise_ramp`): a rising forward command climbs at 2.5 m/s² to 3 m/s, holds 0.5 s, then climbs at
  1.0 m/s² up to 6 m/s and at 3.5 m/s² above. Falls, reverse and lowering the command are not slowed.
- **Hand-up to the Stride branch** (`handup_*`): while the middle band drives at a command of 3.5 m/s or more, a set
  heavy-load flag hands control to the Stride branch (staged: the gallop drives 1 s first). The speed-lag trigger is
  off in practice (`handup_lag` 50 m/s). The direct hand-up for commands 6.0-6.5 is **off** (`handup_direct_lo/hi` 99):
  with it on, a constant 6 m/s command held only 4.7 m/s (below).
- Everything else (input clip, heading hold, unstick, gyro calibration, tilt estimate, torque backstop on the measured
  actuator curve, wheel clip ±33 rad/s) is version 9's.

## Networks

| file in `final_policy/nets` | in this build | from |
|---|---|---|
| `trot_2p8_to_6_ms.pt` | **new**: trot, middle band below a 5.9 m/s command | `trot_gallop_chain/stages/09a_trot_roll_lock_step_reward/checkpoints/model_50.pt` |
| `gallop_6_to_6p5_ms.pt` | **new**: gallop, middle band from a 6.0 m/s command | `submission/final_weights.pt` (stage 11 of `trot_gallop_chain/`, checkpoint 100) (also `submission/final_weights.pt`) |
| `slow_rolling_below_3_ms.pt`, `slow_shove_recovery_below_3_ms.pt` | as version 9 | `wheel_limit_chain/` |
| `gallop_3_to_6p5_ms.pt` | as version 9, now only as the Stride branch's nominal slot (reverse, pose, below its terrain band) | `wheel_limit_chain/` |
| `stride_robust_6_to_6p25_ms.pt`, `stride_sprint_above_6p25_ms.pt`, `stride_recovery.pt`, `stride_grip_*.pt` | as version 9 | `wheel_limit_chain/`, `multi_net_policy_training/` |
| `tilt_est.pt` | as version 9 | as version 9 |
| `gallop_recovery_4p75_to_5p5_ms.pt` | **not used** (its middle-band slot now holds the trot); kept so the version 9 layout still builds | `wheel_limit_chain/` |

Both new networks are 1024-512-256 actors (16 actions). Each file is the trained actor written into the nominal slot of
a copy of Stride v3's composition by `trot_gallop_chain/code/build_candidate.py --control` (Stride v3's `final.pt` from
`multi_net_policy_training/stride_v3/stride_v3_release/` as `code/submission/`): it takes the tree's 360 observations, adds the
heading-filter inputs the actor was trained with (62 values per step instead of 60), and keeps Stride's pose, robust,
sprint and recovery experts, which only blend in from a measured 7 m/s (the middle band hands over at 6.5). Both come from one lineage that starts from a net trained from scratch with the wheels locked; the whole chain, with code,
parameters and checkpoints for every stage, is in `trot_gallop_chain/` (see its `README.md`). In short:

- **Trot** (stage 09a): the initial trot (stage 08 `model_299`: payloads, shoves, surfaces, wheel-speed cap) fine-tuned
  50 iterations with a stepping reward at forward commands of 2.8 m/s and up, against the rolling lock (wheels near
  their 33 rad/s cap, no stepping, about 2.4 m/s).
- **Gallop** (stages 09b -> 10 -> 11): the initial trot fine-tuned with gait-phase rewards (trot -> bound -> gallop over
  6.0-6.6 m/s, flight reward) and an action anchor to version 9's sprint net at commands of 6.5 and up (`model_299`);
  then 30 % of resets started from recorded trot states at 5.4-6.4 m/s with commands 6.2-7 (`model_200`); then a
  hip-angle band penalty against hip tuck-in (`model_100`).

## Results

Simulation only. Settings for everything below unless noted: organisers physics, bench leg-motor curve with mirrored
braking, Mahony attitude (kp 0.5), 5 ms action delays, IMU noise off, seed 42. Test files: `trot_gallop_chain/eval/`.

**This build, constant forward command from standstill** (`load_suite.json` cases; best speed held for 2 s; leg motor
saturation = worst leg joint's share of time with the requested torque outside the measured window):

| case | speed held | leg motor saturation | fell |
|---|---|---|---|
| 0 kg, command 5 | 5.15 m/s | 0.057 | no |
| 0 kg, command 6 | **6.34 m/s** | 0.158 | no |
| 0 kg, command 7 | 6.44 m/s | 0.124 | no |
| 6 kg, command 6 | **5.75 m/s** | 0.176 | no |

With the direct 6.0-6.5 hand-up switched on (everything else equal) the same cases give 5.15 / **4.71** / 6.44 / **4.76**
m/s: at a 6 m/s command the Stride branch took over and held only about 4.7 m/s. That is why it is off.

**The gallop alone** (gait loop, `eval/score.py`; built with a 1.2 m/s² rise limiter, 7 m/s cap, wheel clip ±33):

| command (m/s) | 6.0 | 6.25 | 6.5 | 6.75 | 7.0 | back to 6.0 | sudden 0 -> 7 |
|---|---|---|---|---|---|---|---|
| speed (m/s) | 5.82 | 6.63 | 6.35 | 6.26 | 6.32 | 5.93 | 5.17 |

No falls; tracking error above 6 (|v - 6.5|) 0.408, the best of the gallop checkpoints that never fell; leg motor
saturation above 6 m/s 0.306 (gate 0.21); hip tuck-in p95 0.294 rad (gate 0.20). The gait is mixed (bound / gallop
phases), not a clean gallop.

**Roll lock** (`rolllock_suite.json` on the realistic floor and, with the `scene_flat.xml` floor argument, on the organisers' flat
floor, 12 standstill starts each at 0 / 6 / 12 kg): **not run on this exact build.** Builds with the same trot in the
same slot and the same switching (another gallop above 6 m/s, which does not drive in these cases below 6) locked in
**2 of 12 cases on each floor**, with no falls: a stick ramp from 0 to 4 m/s over 4 s at 0 kg (rolls at 2.42 m/s) and a
12 kg start held at 2 m/s then raised to 5 (rolls at 2.39 m/s). The same tree with an alternative trot (the stage 08
trot fine-tuned against rolling at the lock speed, not in this build) had 0 locks on the realistic floor and 1 on the
organisers' floor.

**Interactive check** (phone-driven sim; simulator motor law, not the bench curve; 0.5 ms RK4 physics): a full-stick
start from standstill rolled at 2.36-2.45 m/s (wheels about 29.4 rad/s) until the stick was released and pushed again;
then it trotted up and galloped at 5.2-6.3 m/s.

**Not run on this build:**
- the team's 886-case protocol;
- the organisers'-floor loop at 0 and 12 kg over commands 3-8 m/s with wheel share above 33 rad/s, leg saturation
  and hip tuck-in;
- the full stress arena;
- the 0 -> 8.5 m/s dash (`dash_0_to_8p5_ms.json`). In earlier builds of this tree family the dash ended at 6.5-6.7 m/s.

## Known limitations

- **Rolling lock of the trot** at about 2.4 m/s on slow stick ramps to about 4 m/s and on some loaded starts (above).
- **Top speed about 6.3-6.5 m/s.** The Stride sprint only takes over once the speed passes 6.5 m/s, and the gallop
  alone holds about 6.3 m/s, so at commands of 7-8.5 m/s the robot mostly stays on the gallop.
- The gallop's leg motor saturation above 6 m/s (0.306 alone) and hip tuck-in (0.294 rad) are above the gait loop's
  gates (0.21 and 0.20). In this build at a constant 6-7 m/s command the saturation measured 0.12-0.18.
- The trot command map and the switching thresholds were set by hand from the tests above, not tuned on a large suite.

## Checks done for this build

- `python -I final_policy/build.py <out> --check <tested build>`: max action difference 0 over 3,072 stateful steps between
  this build (made from the exported networks before their debug records were removed) and the build tested above.
- `submission/final.pt` is that build after `final_policy/optimize_pi.py` (Raspberry Pi row padding).
- **Not run:** a rebuild from this commit's `final_policy/` (with the debug-stripped network files) compared against
  `submission/final.pt`.
- `submission/agent.yaml` is the gallop run's (`stages/11_gallop_hip_band/params/agent.yaml`). `submission/deploy.yaml`
  is version 9's, unchanged: it is the whole tree's contract (observation layout, ±33 rad/s wheel clip, commands
  vx -1..8.5, vy and yaw as version 9). It is **not** the gallop run's `params/deploy.yaml`, so check 1 of the PR rules
  does not hold literally: the run's file describes one actor as trained (physics step 2.5 ms with decimation 8, same
  0.02 s policy step; a `heading_feat` term, 62 values per step; forward command up to 7.5 m/s), while the tree's file
  describes what `final.pt` takes and returns (360 observations, the Stride-format state). Joints, action scales, PD
  gains and the shared observation terms and scales are the same in both.

## Checksums

- `submission/final.pt` (padded): `fdd535c7e140b8411a72bdbe30721bd03a0383e29558829722ad02f403964b60`
- the same build before padding: `69508e2ad8eaca6a15e52f5d15c0583d02f4c74ac12bd7826951ff6be0fd29fe`
- `submission/final_weights.pt` (gallop, stage 11 `model_100`): `0d2f71f92cf3970f603291aa42b449082d8720233b857cc907ef0823d0bc9af7`
- `final_policy/nets/trot_2p8_to_6_ms.pt`: `84e6c5e081843a2f5fd93410e6a7c2f63f88c1b3ec54891609643744143728a0`
- `final_policy/nets/gallop_6_to_6p5_ms.pt`: `f4d6707967f9e22dc3969ef162e95ddd9cf49d3790ab6bd1395c3550fc671a91`

The two new network files are the exported actors with their TorchScript debug records removed; a
build from them has not been re-checked (above).

---

# Version 9 (the tree this build changes)

Everything below is version 9's card, kept because the slow networks, the Stride branch, the tilt estimate and the
torque backstop are unchanged. Where it says `final.pt`, it means version 9's build.


# Model card: speed bands v9, round 5.1 hand-over training (`final.pt`)

Version 7 (round 4.1) with its four trained networks replaced by their round 5.1 versions, the fast branch moved down to
6.0 m/s (sprint from 6.25), and
version 6's later load-detector and tilt-guard changes: the same networks trained
further so that each one takes over cleanly from the network before it. The tree, the switching rules, the slow
networks and `deploy.yaml` are version 7's. Everything not listed here is as in the version 7 section below.

## Changes from version 7

| network in `final_policy/nets` | now | training |
|---|---|---|
| `gallop_3_to_6p5_ms.pt` | round 5.1, 600 iterations | `wheel_limit_chain/stages/gallop_3_to_6p5_ms/4_round5p1_handover` (also `submission/final_weights.pt`) |
| `gallop_recovery_4p75_to_5p5_ms.pt` | round 5.1, 600 iterations (resumed at 300) | `wheel_limit_chain/stages/gallop_recovery_4p75_to_5p5_ms/4_round5p1_handover` |
| `stride_robust_6_to_6p25_ms.pt` | round 5.1, 600 iterations | `wheel_limit_chain/stages/stride_robust_above_7_ms/4_round5p1_handover` |
| `stride_sprint_above_6p25_ms.pt` | round 5.1, 800 iterations | `wheel_limit_chain/stages/stride_sprint_above_7p5_ms/4_round5p1_handover` |
| `slow_rolling_below_3_ms.pt`, `slow_shove_recovery_below_3_ms.pt` | round 3 (unchanged) | |

Method (the hand-over layer, neighbours and shares, how it was run): `wheel_limit_chain/code/round5p1_handover/README.md`.

## Speed layout: sprint from 6.25 m/s

No network was retrained for this; only the switching in `final_policy/tree.py` moved.

| forward command | network |
|---|---|
| below 3.05 | slow networks |
| 3.05-4.75 | `gallop_3_to_6p5_ms` |
| 4.75-5.5 | `gallop_recovery_4p75_to_5p5_ms` |
| 5.5-6.0 | `gallop_3_to_6p5_ms` (to the fast branch at 6.0, back at 5.5; was 6.5 / 6.0) |
| 6.0-6.25 | `stride_robust_6_to_6p25_ms` blended into `stride_sprint_above_6p25_ms` (`terrain_low` / `terrain_high` 6.0 / 6.25, were 7.0 / 7.5) |
| above 6.25 | `stride_sprint_above_6p25_ms` (no speed cap; its training range is -0.5 to 9.5 m/s) |

- **Moved down with the sprint:** the recovery net from 6.0 m/s (`recovery_min_speed`, was 7.0); the learned tilt
  estimate over 6.0-6.25 (was 7-7.5); the heading hold up to 6.125 m/s (was 7.25).
- **Not retrained:** the robust net was trained for 7 m/s and up; the sprint net's training commands were -0.5 to 9.5 m/s.

## Ported from version 6 (version 6's commits after `727794e`)

- **`c5c7ec5`:** the heavy-load detector no longer waits 50 steps after a command change, and no longer raises its
  threshold by 0.5.
- **`a258687`:** a second heavy-load detector, with a 1.5 s window and its own constants (`final_policy/loadgate_v2_w75.json`).
  It runs from 5 m/s up, and either detector latches the flag. Its constants were fitted on version 6's inputs, not
  this tree's, and its flag rate here has not been measured.
- **`c0d22fb`:** the fast branch's tilt guard applies the sprint limits once the sprint weight passes 0.5 (not only at
  `v >= 7.5`, which this layout never reaches). It trips after 3 consecutive ticks over a limit and releases below 0.2 rad.
- **`c131e36`:** the back-tester's bench leg curve brakes with the driving curve mirrored (test tooling only).
- **`83f1658`:** class and settings names only (`FastMixer`, `SlowOrFast`, `fast_mixer`, …; old keys still accepted).
  This tree keeps its own descriptive network file names.
- **Check:** with all of the above switched off and the old thresholds restored (a `--variant`), the build is
  action-identical to the previous version 9 `final.pt` (`13981c8a…`): max difference 0 over 3,072 stateful steps.
`agent.yaml` is the round 5.1 gallop run's.

## Results

Simulation only; **this combined build has not been evaluated yet.** Builds with one round 5.1 network swapped into
version 7 (`r51_gallop`, `r51_robust` on the team's coordination branch) are being run through the team's protocol;
`r51_robust` has a first minimal report (886 cases).

## Known limitations

- Not evaluated as a whole; whether hand-over training reduces falls at the switches is not yet measured.
- The robust net drives below the band it was trained in (7 m/s and up), in the 6.0-6.25 blend.
- Round 5.1 does not address the 4-6.5 m/s speed stall of version 7.
- Built, like version 7, on version 6 at `727794e`.

## Checksums

- `submission/final.pt`: `6b55a021705029c74ed3a39b240b43eb31c6f2ea2a87b8044d5d873c306943d3`
- `submission/final_weights.pt` (round 5.1 gallop): `30eb2ff8bad7880eec49940839e6720f9b7309c93e86ee6372b44adc324aa837`

---

# Model card: speed bands v7, wheel speed under load limited (`final.pt`)

Speed bands v6 with the same tree and network shapes, with six of its networks fine-tuned so that the wheels stay at or
below 35 rad/s under load. The 45 rad/s figure remains the motor's no-load speed. Everything not listed here is as in the
v6 section below.

**Base:** this build uses version 6 at commit `727794e`. It does **not** contain the later version 6 commits (changes to
the heavy-load detectors, the tilt guard at the sprint hand-over, the network renames, and the back-tester braking fix).

## Changes

| net in `final_policy/nets` | rounds | checkpoint |
|---|---|---|
| `gallop_3_to_6p5_ms.pt` | 3, 4, 4.1 | `wheel_limit_chain/stages/gallop_3_to_6p5_ms/3_round4p1_self_collision_x1p5` (also `submission/final_weights.pt`) |
| `gallop_recovery_4p75_to_5p5_ms.pt` | 3, 4, 4.1 | `wheel_limit_chain/stages/gallop_recovery_4p75_to_5p5_ms/3_round4p1_self_collision_x1p5` |
| `stride_robust_above_7_ms.pt` | 3, 4, 4.1 | `wheel_limit_chain/stages/stride_robust_above_7_ms/3_round4p1_self_collision_x1p5` |
| `stride_sprint_above_7p5_ms.pt` | 3, 4, 4.1 | `wheel_limit_chain/stages/stride_sprint_above_7p5_ms/3_round4p1_self_collision_x1p5` |
| `slow_rolling_below_3_ms.pt`, `slow_shove_recovery_below_3_ms.pt` | 3 | `wheel_limit_chain/stages/{slow_rolling_below_3_ms,slow_shove_recovery_below_3_ms}/1_round3_wheel_clip34` |

The network files were renamed in version 7 (actions unchanged; `final_policy/build.py --check` prints 0):

| until version 6 | from version 7 | drives |
|---|---|---|
| `gallop.pt` | `gallop_3_to_6p5_ms.pt` | the gallop band, 3.05-6.5 m/s (and Stride's nominal slot) |
| `gallop_lo.pt` | `gallop_recovery_4p75_to_5p5_ms.pt` | the gallop band's recovery net, 4.75-5.5 m/s |
| `slow_calm.pt` | `slow_rolling_below_3_ms.pt` | below 3.05 m/s |
| `slow_shove.pt` | `slow_shove_recovery_below_3_ms.pt` | below 3.05 m/s while the gyro reports a shove |
| `stride_robust.pt` | `stride_robust_above_7_ms.pt` | Stride's robust expert, blended in from 7 m/s and at the start of a dash |
| `stride_sprint.pt` | `stride_sprint_above_7p5_ms.pt` | Stride's sprint expert, blended in from 7 to 7.5 m/s |

- `deploy.yaml`: the four wheel velocity targets are clipped to +-33 rad/s (was +-45). `final_policy/clamp_consts.json` matches.
- `agent.yaml`: the round 4.1 gallop run's. The tree is a composite, so each network's own training parameters are in
  `wheel_limit_chain/stages/<network>/` (`params/` and `history.yaml`).
- Training method, rewards and parents: `wheel_limit_chain/README.md`.
- The debug members of `stride_robust_above_7_ms.pt` and `stride_sprint_above_7p5_ms.pt` were removed (they recorded local file paths); a
  rebuild from `final_policy/nets` still gives `submission/final.pt`'s actions exactly (difference 0).

## Results

Simulation only. 11,799 runs per build (shoves up to 300 N), one run per case, mirrored motor braking. The reference is
version 6 at its later commit `c0d22fb`, which is newer than this build's base.

| | reference | this build |
|---|---|---|
| runs that tipped over | 878 | **716** |
| runs with any fall event | 1,831 | **1,504** |
| runs with a self-collision | 1,217 | **765** |
| on-ground time above 35 rad/s, forward commands, pooled / worst wheel | 8.46 / 9.29 % | **0.11 / 0.16 %** |
| the same above 6 m/s | 12.49 / 13.43 % | **0.23 / 0.34 %** |
| median settled speed error at a 4 m/s command (4-7 m/s block) | **0.14 m/s** | 0.88 m/s |
| the same at 5 m/s | **0.36 m/s** | 2.11 m/s |
| the same at 7 m/s | **2.04 m/s** | 3.84 m/s |

## Known limitations

- **It does not reach commanded speeds from about 4 m/s up.** It settles near 3 m/s for commands of 4 to 7 m/s. Part of
  its lower fall and power figures comes from moving more slowly.
- Shoves of 250 N while cruising tipped 4.7 % of runs; the reference tipped in none of them.
- 25 degree slopes, the 100 m dash and heavy payloads remain frequent failure cases.
- Not run on the real robot. Latency on the Raspberry Pi 4B was not measured for this build.
- It lacks the later version 6 changes listed under **Base**.

## Checksums

- `submission/final.pt`: `59c136ea9ea1a590d4717792b8fa9caf020e6a281186bad57f86eda01fd38544`
- `submission/final_weights.pt`: `006baf6f84f17357998dc589c8616a5c38338251c69542015af16d60e5bdc1b7`

---

# Model card: speed bands v6 (`final.pt`)

Speed bands v5 with a recovery network for the gallop's band, two switching changes and a gentler brake under a heavy load. Everything not listed here is
v5's, described in the v5 section below.

## Changes relative to v5

1. **Gallop-band recovery network** (`final_policy/nets/gallop_lo.pt`, gallop chain stage 19). v5 had a recovery network only
   above 7 m/s (Stride's), and on the measured motor curve most falls under shoves came from forward commands of 5-7 m/s.
   Stage 19 trains v5's gallop on from disturbed starts at 4-7 m/s (body tilted up to 20°, angular kicks up to 2.5 rad/s,
   sideways slide up to 1 m/s, half of the episode resets) and 150-300 N shoves with a rise time of 0-0.08 s, with a tilt
   penalty from 12°, a body floor of 0.30 m and the measured leg-actuator curve in training. It falls far less at 5-6 m/s
   but runs about 0.7 m/s under a 7 m/s command, so it shares the gallop slot with v5's gallop through a switch
   (`CmdSplit`):
   - one network drives at a time, chosen by the forward command with hysteresis: the recovery network from 4.75 up to
     5.5 m/s, the gallop at 5.75 m/s and above and below 4.25 m/s; between the thresholds the current choice is kept, so
     at a steady speed only one network runs;
   - a brake (the newest forward command more than 1 m/s below its six-frame maximum) hands over to the gallop at once
     and keeps it for 1.5 s;
   - any other change cross-fades over 0.2 s, the only time both networks run.
   Below 4.25 m/s the gallop keeps driving, so a 10 cm curb at 4 m/s is taken as in v5.
2. **Band deceleration 3 m/s² below 6 m/s** (v5: 2): a falling command lowers the gallop band's speed faster, so a brake
   hands back to the outer policy sooner. Above 6 m/s it stays at v5's 2 m/s²: at 3 m/s² a brake from sprint speed with a
   top-heavy payload (10 kg mounted 14 cm up, forward of the centre) tipped nose-down about three times as often as in v5.
3. **Shoved turns in place:** a shove during a turn in place releases the turn latch (the slow nets' shove detector,
   copied into `SpeedBands`), so the slow nets and their shove net take the turn instead of the gallop; for 0.5 s after
   the turn command reverses, the detector ignores its yaw term.
4. **Faster on a Raspberry Pi 4B** (`final_policy/optimize_pi.py`, same actions): see "Latency" below.
5. **Heavy-load brake** (`SpeedBands`, `load_gate`). A fixed detector watches 2 s (100 steps), starting 1 s after the
   forward command last changed, while it is constant and at least 4 m/s: thigh-velocity sign share, calf mean and extension share, wheel-speed ripple,
   thigh and calf speed RMS, gravity x and pitch-rate RMS, all from the newest observation frame. Each is z-scored against
   an unloaded baseline per command (4 / 5 / 6 / 7 / 8.5 m/s, interpolated), weighted and summed; above the threshold the
   load flag is set and kept until `reset()`. With the flag set, a brake lowers the band speed at 2 m/s² at every speed,
   starting from the wheels' rolling speed + 1 m/s when that is below the command (a loaded robot runs well below it),
   and the gallop slot sees that ramp instead of the step to the new command; once the band speed is below 3.05 m/s (the
   hand-back to the slow nets) the outer policy sees it too. Above that the outer policy (Stride's nets) keeps its own
   brake: a shoved, loaded brake from 7-8.5 m/s did worse with the ramp. Without the flag nothing changes. The detector
   was fitted on one seed of cruises with and without 5-10 kg and checked on another; replayed through this file on
   both seeds (304 unloaded runs, 320 with 10 kg) it flagged 10 kg at 6-7 m/s in every run and 2 unloaded runs, mid-run
   on 6 cm step waves, where a flag only gives a gentler stop.

`--variant '{"gallop_split_on": false, "speed_bands": {"decel": 2.0, "shove_turn_release": false, "load_gate": false}}'` gives v5's tree
back (max action difference 0 against v5's `final.pt`).

| commanded speed | network that drives (v6) |
|---|---|
| below 3.05 m/s | **outer**: the slow nets, rolling on the wheels |
| 3.05 to 4.25 m/s | **gallop** |
| 4.25 to 4.75 / 5.5 to 5.75 m/s | the one already driving (hysteresis) |
| 4.75 to 5.5 m/s | **gallop-band recovery network** |
| 5.75 to 6.5 m/s | **gallop** |
| any band speed, for 1.5 s after a brake | **gallop** |
| above 6.5 m/s | **outer**: as in v5 (gallop up to 7 in Stride's nominal slot, then robust and sprint nets) |

## Evaluation of v6

All on the measured leg-actuator curve, against v5 and against v5 with items 2 and 3 only ("v5 + 2, 3"), same tools.

**Stress levels** (the back-tester's default physics, true tilt, no sensor noise): 14 levels of shoves, payloads (most
runs carry 5-10 kg off-centre), low grip, weak motors, terrain and brakes, plus the same shoves capped at 300 N as an
instant step, 0.04 s and 0.08 s force ramps and equal-impulse ramps; seeds 42 and 43; 16,671 runs every policy finished
("v6, 3 m/s² everywhere" is v6 without item 2's split; 40 of the v6 runs ended in a runner error and are not counted):

| policy | falls | unsafe runs | self-collisions | runs with the body below 0.30 m | falls at 5-5.75 / 5.75-6.5 / above 7 m/s |
|---|---|---|---|---|---|
| **v6** | **413** | 2,264 | 1,821 | 4,446 | **77** / 91 / **114** |
| v6, 3 m/s² everywhere | 438 | **2,235** | 1,805 | **4,430** | 77 / 91 / 139 |
| v5 + 2, 3 | 643 | 2,425 | **1,791** | 4,506 | 275 / **88** / 147 |
| v5 | 815 | 2,832 | 2,042 | 4,540 | 275 / 239 / 129 |

**Heavy-load brake (item 5)**, payload suites (falls / unsafe runs):

| | 4-7 m/s cruise then brake, 10 kg at 0.24 m centred or 7 cm forward and sideways, 5 kg (56) | brakes from 8.5 m/s with payloads (54) | team protocol payload block (480) |
|---|---|---|---|
| **v6** | 2 / 2 | 6 / 8 | 7 / 9 |
| v6 with the outer ramp at every speed, no settle or margin | **1 / 1** | **5 / 7** | **6 / 8** |
| v6, ramp in the gallop slot only | 22 / 22 | 11 / 13 | 12 / 14 |
| v6 without item 5 | 32 / 39 | 14 / 17 | 15 / 18 |
| v5 | 36 / 38 | 17 / 20 | 18 / 21 |

Stress levels, the 16,326 runs every variant finished (falls / unsafe runs / mean progress):

| | falls | unsafe | progress |
|---|---|---|---|
| **v6** | 413 | **2,201** | 0.725 |
| v6 with the outer ramp at every speed | 434 | 2,251 | 0.729 |
| v6, ramp in the gallop slot only | **397** | 2,206 | 0.728 |
| v6 without item 5 | 413 | **2,201** | 0.725 |

The stress levels' loaded brakes mostly come about 4 s after the command step, before the detector's first full window,
so v6 acts exactly as v6 without item 5 in all but 38 of 16,492 stress runs; the payload suites cruise long enough to be
flagged. The gate below
is unchanged (no payload, never flagged).

**Brakes with a top-heavy payload** (10 kg at 0.14-0.24 m up, centred or 7 cm forward / back; brakes from 6.5-8.5 m/s to
0 or 3, some shoved; 12 cases x 8 trials x 3 seeds = 288 runs per policy, on the second test bench below):

| policy | falls | unsafe runs | falls, 10 kg high and 7 cm forward (of 24) | median peak pitch in that case |
|---|---|---|---|---|
| **v6** | **12** | 31 | **4** | **51°** |
| v6 with 3 m/s² above 6 m/s | 31 | 41 | 15 | 67° |
| v5 | 10 | 27 | 7 | 60° |

The team test protocol's payload cases (480 runs on level ground and grass, incl. 10 kg 14 cm up and +-7 cm, each
ending in a brake): v6 15 falls, v6 with 3 m/s² above 6 m/s 23, v5 18.

**A second test bench** (a different machine and scorer: a 4-7 m/s level with 300 N shoves as steps and ramps, a holdout
level and a hard level with shoves capped at 300 N; seeds 42-44, 2,136 runs per policy):

| policy | falls (excl. a 2 m drop all fall from) | falls + self-collisions | runs with the body below 0.30 m | runs tilting 17° or more |
|---|---|---|---|---|
| **v6** | **0** | **1** | **35** | 420 |
| v5 + 2, 3 | 0 | 4 | 40 | 421 |
| v5 | 1 | 5 | 40 | 419 |

The same bench grades the settled forward-speed error per case (target within 0.5 m/s): v6 1,285 cases on target,
v5 1,209. Motor usage within 3 % of v5 on all three seeds.

**Gate** (realistic sensing as in the v5 section; mean forward speed over the second half, one seed):

| cmd | v5, friction 1.0 / 0.5 | v6, friction 1.0 / 0.5 |
|---|---|---|
| 4 | 4.11 / 4.30 | 4.11 / 4.30 |
| 5 | 5.36 / 5.58 | 5.27 / 5.51 |
| 6 | 5.94 / 6.63 | 5.95 / 6.63 |
| 7 | 6.72 / 7.51 | 6.74 / 7.48 |
| 8 | 8.48 / 8.73 | 8.64 / 8.47 |
| 9 | 8.06 / 8.61 | 8.06 / 8.61 |

Commands 1-3 are unchanged. No run falls or self-collides; the brake from 8.5 m/s dips 9.0° nose-down (v5 on this seed
12.3°), it gets out of the 14 cm pothole at both commands. Over five seeds (v5 + 2, 3 in brackets): cmd 7 / 8 / 9 at
friction 1.0 give 6.66 / 8.39 / 8.44 m/s (6.65 / 8.39 / 8.44), cmd 6 at friction 0.5 6.58 (6.61), cmd 8 at friction 0.4
7.41 (7.79); the brake from 8.5 m/s dips 10.4° on average, at most 11.7° (10.5°, 17.3°), from 6 m/s 8.5°, at most 11.2°
(9.2°, 14.0°). **Motor usage** on the gate runs (per joint group:
torque RMS, mean absolute power, unmet torque, share of steps past the motor curve) is v5's within 1 %.

**10 cm curb at 4 m/s** (8 trials): lowest body height above the ground 0.27-0.34 m, the same as v5.

**Latency on a Raspberry Pi 4B** (Torch 2.1.2, one thread, `submission/load_low_latency.py`, the eqcheck observation
stream, 4,950 timed steps per fresh process, two processes, no thermal throttling). `final.pt` is the built tree passed
through `final_policy/optimize_pi.py`: every dense weight matrix with at least 128 inputs is stored with 8 unused floats at the
end of each row (same coefficients and shapes; the padded row stride avoids a slow matrix-multiply path on the Pi's CPU),
the graph is frozen (`reset()` kept) and redundant full-tensor slices are dropped. Its actions equal the plain build's:
max difference 0 over 2,650 steps on the Pi and on x86, and over the 3,072-step build check.

| | v5 + 2, 3, plain build | v6 `final.pt` |
|---|---|---|
| median | 17.9 / 17.8 ms | 16.5 / 16.7 ms |
| p99 | 46.7 / 46.8 ms | 34.8 / 35.1 ms |
| steps over 20 ms | about 23 % | 4.7 % (466 of 9,900) |
| steady 6 m/s (one network), median / p99 | | 17.7 / 37.6-43.1 ms |

## Known limitations of v6
- **Pi 4B:** about 5 % of steps still take longer than the 20 ms control period; during the 0.2 s cross-fades both
  gallop-slot networks run and every fade step misses (nine in a row). A brake hands over at once (no fade).
- Ramps are unchanged from v5 (the recovery network was not trained on them).
- Heavy load: the load is flagged only after about 4-5 s of steady running at 4 m/s or more, and at 4-5 m/s often not
  at all; those brakes are v6's without item 5. The Pi timing above is for v6 without item 5; the detector adds one
  100 x 11 buffer and its means per step (not yet timed on the Pi).
- At friction 0.4 a command of 8 m/s averages 7.41 m/s over five seeds (v5 + 2, 3: 7.79).
- Brakes from 6.5 m/s with a top-heavy payload: 5 of 24 tip against v5's 2 (3 m/s² still applies below 6 m/s).
- Everything listed for v5 below still applies.

---

## Speed bands v5 (the base of v6)

Speed bands v4 made ready for the robot's real sensors, with a new gallop and new
slow nets. Changes relative to v4:

1. **New gallop** (`final_policy/nets/gallop.pt`): gallop chain stages 14-18 (`gallop_chain/stages/`), trained on from v4's
   stage 13. Its heading feature integrates the Euler yaw rate instead of the body-z rate (stage 13 drifted about -19°
   in 15 s at 4 m/s); it is trained on the projected gravity of a Mahony filter with gyro bias (the robot's attitude
   filter) instead of the true tilt; it tracks the command from both sides up to 9 m/s with a heading-drift penalty;
   and it keeps its knees at least 0.13 m up. Stage 18 (item 11) lowers its training action noise; its checkpoint is
   `final_weights.pt`.
2. **New slow nets.** `slow_calm.pt` (`multi_net_policy_training/slow_net_sideways/10_rolling_up_to_4_exported_slow_calm/`,
   then stage 12, item 11) is v4's rolling slow net trained to roll up to 4 m/s, so that it, not the gallop, drives a 3 m/s command (2.88 m/s
   on its own, legs still). `slow_shove.pt` (`.../11_force_shoves_exported_slow_shove/`, then stage 13) is that net trained under
   100-300 N force shoves; it drives during shoves and in the hole escape, replacing v4's shove net
   (`final_policy/training/slow_shove_02_final/`). The shove switch reacts earlier (`slow_net` on_lo/on_hi 1.0/1.8, v4 1.4/2.2).
3. **Bands moved up:** slow nets below 3.05 m/s (v4: 2.5), the gallop from 3.05 to 6.5 (hand-back 2.8 / 6.0), Stride's
   switch at 3.05 / 3.5 (v4: 2.5 / 3.0). In the gallop's band a falling command lowers the band speed at 2 m/s² (v4: 3).
4. **Speed-up ramp** (`RiseRamp`): a rising command climbs at 2.5 m/s² to 3 m/s and holds there 0.5 s, so the slow net
   settles before the gallop takes over; above 3 m/s the command passes straight on.
5. **Turn in place** on the gallop: a yaw command of at least 0.3 rad/s at a forward command under 0.5 m/s goes to the
   gallop, with its yaw command raised by an integral of the gyro's yaw-rate error.
6. **Heading hold** (`HeadHold`): a heading and sideways hold with no leak, added to the turn command from 0.5 to
   7.25 m/s while driving straight, aimed at the gallop's measured sideslip. It lets go after a shove, a large roll or
   an unexpected yaw rate; without that release its corrections doubled the arena's self-collisions under shoves.
7. **Real-sensor fixes** (from an earlier v5 build): the robust and sprint nets exported with the
   heading filter they were trained with (20 s, Euler yaw rate; v4 used the exporter's 4 s body-z defaults); a tilt
   estimator (`nets/tilt_est.pt`, `TiltFix`) in place of the attitude filter's tilt from 7 to 7.5 m/s, where the
   sprint net drives; a gyro-bias calibration while standing (`GyroCal`), which also undoes the tilt the bias causes in
   the attitude filter (`tilt_kp` 0.5) and tracks the yaw bias from wheel odometry below 3.05 m/s.
8. **Torque backstop** (`Clamp`; v4 had none): each leg PD target is held inside the measured actuator curve widened by
   one plateau, so only large excursions are cut; the inner policy sees its own unclamped actions.
9. **Faster.** A network whose output is unused this step only updates its heading filter, and a network used twice
   shares its weights. The scalar bookkeeping around the networks (heading filters, Stride's guards, gyro calibration,
   the episode-start test and the band and steep-climb logic) reads each step's observation and state once into plain
   numbers instead of running thousands of one-element tensor operations: about 1,700 operations per step instead of
   3,800. One step takes about 0.85 ms instead of 1.45 ms (idle laptop, one thread, the default `torch.no_grad()`;
   0.71 against 1.17 ms with `torch.inference_mode()`), all inside `final.pt`, so the robot's runner needs no change.
   The scalar logic runs in double precision where the tensors were single, so actions differ from running every net
   in single precision by at most 1.35e-3 (3,072 stateful steps). `final.pt` is 10.7 MB instead of 13.5 MB (Stride's
   unused control actor and sprint-confidence classifiers are left out).
10. **Steep climbs** (`SpeedBands`). The networks learned on flat ground to keep gravity straight down in the body frame,
    so on a ramp they held the body closer to level with the world than to the ramp: on 20° at 1-3 m/s the body ran 7-10°
    nose-down relative to the plane, and below 3 m/s the rolling slow net slid back down a 25° ramp. `SpeedBands` now estimates the ground slope
    as the body pitch plus the ground's pitch under the body, taken from the four wheel centres (leg kinematics on the
    joint angles), smoothed over 0.5 s.
    - **Above 12° uphill for 0.5 s**, the gallop drives below 3.05 m/s as well, with a forward command of at least
      4 m/s, so it steps up the ramp instead of rolling. It hands back after 1 s below 8°.
    - **Above 5 m/s on such a ramp**, the gallop keeps driving with its forward command capped at 5 m/s, instead of
      the sprint nets taking over above 6.5. Those nets were never trained on ramps: at 8.5 m/s they made 0.58 m/s up
      20°, where the gallop makes 1.94 (15°: 2.29 -> 2.43 m/s; 10° is below the 12° switch and unchanged; 12 s from
      standstill, measured motors). The full command returns when the climb ends.
    - **While it climbs**, both children see the gravity tilted by the slope above 6-10°, so they hold the body parallel
      to the ramp. Only then: on flat ground the attitude filter leans nose-up while the gallop accelerates, and
      downhill the nets' level posture brakes better.
    - **Not on stairs.** The arena's 10 cm stairs average 27°, and starting the climb or the levelling there made the
      robot pitch over (32 falls in 80 stair runs, against none without the block). A riser shows up as one wheel's
      height under the body (leg kinematics, the four wheels' mean removed) changing by more than 4 cm within 0.1 s;
      rolling up a smooth ramp moves it at most 1.3 cm. For 2 s after a riser the climb does not start, and for 10 s
      after one it starts only while the wheels roll forward: stuck nose-up against a step the wheels stand still,
      while a robot slowing on a ramp is never near a riser.
11. **Low action noise in training.** The organisers ask for a training-log `Mean action std` below 0.3 (rsl_rl: the
    mean over the 16 actions of the Gaussian policy's std). The gallop and the two slow nets logged 0.57-0.79 (std capped
    at 0.9, entropy bonus 0.002). Each was trained 200 more iterations with the std capped at 0.28, entropy bonus 0.0005
    and a fixed learning rate of 1e-7, same rewards and conditions, warm-started with every std clamped to 0.28, so their
    logs read 0.28 at every iteration (gallop chain stage 18, slow-net stages 12 and 13, each with its `training_log.csv`).
    The largest change of any weight is 0.0001-0.0002 (a 1e-6 version moved them
    0.0010-0.0014 and lost about 0.4 m/s at a 7 m/s command). Stride's retrained robust and sprint nets ended their training at
    a mean std of 0.29 and 0.21 (their checkpoints' `std_param`); the recovery net and the classifiers are Stride's
    released files. `final.pt` holds the mean networks only, so it adds no noise at deployment.

Unchanged from v4: the weights of Stride's robust, sprint, recovery and classifier networks (robust and sprint
re-exported with their trained heading filter, item 7), the brake ramp (6 m/s²) and the hole escape's logic (it now
charges with the new shove net).

Removed: Stride's pose net (crouch / pitch / roll commands). It only ran on a non-zero pose command, which no test
sends; without one the tree's actions are unchanged (max difference 0). Stride's nominal slot now calls the gallop directly.

| commanded speed | policy that drives |
|---|---|
| below 3.05 m/s | **outer**: the slow nets (calm, and the shove net during shoves), rolling on the wheels |
| 3.05 to 6.5 m/s | **gallop** |
| below 3.05 m/s on an uphill steeper than 12° (not on stairs) | **gallop**, forward command at least 4 m/s |
| above 5 m/s on an uphill steeper than 12° (not on stairs) | **gallop**, forward command capped at 5 m/s |
| above 6.5 m/s | **outer**: the gallop up to 7 (in Stride's nominal slot), blended through the robust net into the sprint net from 7 to 7.5, the sprint net above; the tilt estimate blends in over the same 7 to 7.5 |

`final_policy/README.md` has the full tree.

## Interface
- **Input:** the stock 360-value deploy observation (`deploy.yaml`), 50 Hz. `deploy.yaml` is identical to v6's except the wheel clip (±33 rad/s).
- **Output:** 16 actions (12 leg joints, 4 wheels).
- **Commands:** vx -1..8.5 m/s, vy ±0.5 m/s, wz ±1 rad/s, the pose commands are read but there is no pose net (see above). Larger commands are clipped to these ranges.
- **Internal state:** heading filters in every actor, the tilt estimator's GRU state, the gyro bias, the heading hold's
  integrals, the ramp and the switching blocks' timers, so `final.pt` must be called once per control step. `reset()`
  resets all of it except the gyro bias, which carries over between episodes like a calibration.
- **Size (v6):** 2,583,542 parameters stored, 10.7 MB. v5: 2,226,278, 9.2 MB (v4: 3.32 M, 13.5 MB). The gallop and the shove net each fill two
  slots and share their weights; counted once per slot, the tree has 2,940,806.

**Why `deploy.yaml` differs from the gallop run's.** `final.pt` is a tree of 12 networks behind one contract (v6; v5: 11), the
stock deploy observation, as in v3 and v4; `final_policy/build.py` copies `submission/deploy.yaml` unchanged. v4 was in the
same position: its `deploy.yaml` also differed from its gallop run's (stage 13). The gallop run's own `deploy.yaml`
(`gallop_chain/stages/18_low_action_std_exported_gallop/params/deploy.yaml`, written by `python gallop_chain/restore_params.py 18`)
describes its training setup. Every difference from `submission/deploy.yaml`:
- an extra `heading_feat` observation term (62 values per frame instead of 60);
- 2.5 ms physics with decimation 8 (the contract: 5 ms with decimation 4; both 50 Hz);
- wider pose-command ranges and a forward-command range of -8.5..8.5 m/s (the contract: -1..8.5);
- the training-side observation functions `imu_ang_vel` and `mahony_projected_gravity` (the Mahony filter simulated in
  training; on the robot the attitude filter runs outside the policy and the policy reads its gravity as
  `projected_gravity`);
- the contract's own descriptor sections for the tree (`policy_state`, `conditional_command_limits`, `pose_gate`,
  `traction_gate`, `sprint_adapter` and two notes), which the run's file does not have.

Joint gains, action scale, default joint positions, observation scales and clips, and the history layout are the
same. Stage 13's run `deploy.yaml` differs from stage 16's only in the two observation function names, so the gallop is
exported with stage 13's params: `make_submission.py`, then `final_policy/hip_clamp.py` and `final_policy/euler_gallop.py`. The
wrapper computes the heading feature from the stock observation, so the exported gallop takes the stock contract.
`agent.yaml` is stage 18's own.

## Evaluation

"Before" below is v5 without the low-noise fine-tunes of item 11 (same tree, the stage 17 gallop and the stage 10 / 11
slow nets), re-run with the same tools on the same day.

**Arena** (28 suites at seeds 42 and 43, 4,640 runs per policy, the back-tester's default physics (MuJoCo RK4 at its
standard 5 ms step), true tilt, no sensor noise). Unsafe run = a fall (tilt over 70°) or any two parts touching.
Flat dash = best 2 s on the flat and the top-speed dash suites. v4's rows are from the same tool.

| policy | motors | falls | self-collisions | unsafe runs | progress | flat dash best 2 s |
|---|---|---|---|---|---|---|
| **v5** | simulator | 342 | 322 | **659** | 0.646 | 7.40 / 7.47 m/s |
| v5 before | simulator | 337 | 303 | 640 | 0.644 | 7.41 / 7.49 m/s |
| v4 | simulator | 391 | 334 | 725 | 0.685 | 7.55 / 7.46 m/s |
| **v5** | measured curve | 305 | 340 | **642** | 0.662 | 8.18 / 8.09 m/s |
| v5 before | measured curve | 313 | 350 | 661 | 0.659 | 8.19 / 8.24 m/s |
| v4 | measured curve | 316 | 374 | 688 | 0.703 | 8.42 / 8.42 m/s |

All 4,640 of v5's runs finished on both motor models (84 runs that first hit the back-tester's wall-clock limit on a
busy machine were run again; runs that finished both times gave identical results). Before: 4,601 on the simulator
motors, all 4,640 on the measured curve. On the measured curve v5 has 8 fewer falls and 19 fewer unsafe runs than
before; on the simulator motors 5 more falls and 19 more unsafe runs. The 1e-6 fine-tunes this replaces had 640 / 622
unsafe runs. Progress is lower than v4's. Mean speed over the five flat and top-speed dash runs: 5.94 m/s on the
simulator motors (before 5.94) and 6.51 on the measured curve (before 6.54). Steps and stairs (the six step and stair
scenarios at both seeds, 160 runs, measured curve): 2 falls and 26 unsafe runs (before: 1 fall, 22 unsafe); neither
climbs the stairs, both stop at the first steps.

**Gate** (the realistic back-tester: the organisers' physics, 0.5 ms RK4; Mahony attitude kp 0.5; the hardware
sensor-noise file; 5 ms delays; the measured leg-actuator curve; 1 s standing, then 21 s at the command; one seed).
Mean forward speed over the second half, sideways offset at 100 m, largest heading error, largest roll, lowest knee
height:

| cmd | friction 1.0 | friction 0.5 |
|---|---|---|
| 1 | 1.27 m/s, -1.37 m, 5.6°, 1.0°, 0.211 m | 1.26 m/s, -0.52 m, 2.6°, 1.9°, 0.200 m |
| 2 | 2.07, +0.70, 2.7, 1.3, 0.236 | 2.15, -0.73, 2.4, 0.8, 0.234 |
| 3 | 2.77, -0.20, 2.2, 1.1, 0.236 | 2.91, -0.68, 1.9, 0.8, 0.236 |
| 4 | 4.12, +3.21, 6.8, 4.9, 0.128 | 4.30, +0.08, 1.2, 5.5, 0.122 |
| 5 | 5.37, +2.93, 3.7, 4.9, 0.156 | 5.56, +4.30, 8.0, 6.5, 0.145 |
| 6 | 5.94, -1.90, 2.0, 5.8, 0.166 | 6.64, -2.40, 2.4, 7.0, 0.160 |
| 7 | 6.73, -0.83, 3.8, 10.0, 0.159 | 7.43, -6.39, 8.2, 10.6, 0.155 |
| 8 | 8.27, -5.75, 6.0, 16.6, 0.117 | 8.47, +3.60, 19.0, 17.4, 0.094 |
| 9 | 8.11, -1.07, 19.9, 17.5, 0.131 | 8.36, +1.86, 6.9, 19.5, 0.106 |

No run falls or self-collides. Starts and brakes on the same setup (largest nose-down pitch / lowest knee height):
start to 8.5 m/s 7.4° / 0.129 m, start to 4 m/s 7.6° / 0.132 m, brake from 8.5 9.0° / 0.108 m, from 6 6.5° / 0.157 m,
from 3 0.1° / 0.181 m. Single-seed gate rows move by several degrees and metres between seeds even for networks that
differ by less than 1e-5 per weight, so the five-seed figures below are the ones to compare.

Over five seeds (measured curve; mean speed, mean / largest sideways offset at 100 m):

| case | v5 | v5 before |
|---|---|---|
| cmd 7, friction 1.0 | 6.64 m/s, 6.6 / 8.7 m | 6.63 m/s, 6.4 / 8.6 m |
| cmd 8, friction 1.0 | 8.41 m/s, 10.4 / 13.1 m | 8.37 m/s, 7.7 / 11.7 m |
| cmd 9, friction 1.0 | 8.52 m/s, 8.3 / 10.4 m | 8.36 m/s, 8.0 / 11.3 m |
| cmd 6, friction 0.5 | 6.54 m/s, 2.3 / 4.2 m | 6.39 m/s, 3.5 / 7.6 m |
| cmd 8, friction 0.4 | 8.48 m/s, 3.8 / 7.8 m | 7.83 m/s, 2.9 / 9.2 m |
| cmd 9, friction 0.2 | 6.31 m/s, 4.0 / 6.3 m | 6.42 m/s, 4.3 / 5.2 m |
| brake from 8.5, nose-down mean / largest | 10.0° / 11.7° | 8.9° / 9.9° |
| brake from 6, nose-down mean / largest | 9.6° / 18.7° | 7.5° / 10.7° |

At friction 0.4 and 0.2 (one seed, all nine commands) 4 runs end more than 5 m off the line (before: 6). The 14 cm
pothole at commands 1 and 2: out after 5.0 s both times.

**Heading at speed** (the robust and sprint nets' heading filter as trained; perfect sensors, the back-tester's
default physics, final heading error on the 8.5 m/s dash; measured before item 11, whose nets do not drive at 8.5 m/s):

| motors | v4 | v5 robust / sprint nets |
|---|---|---|
| simulator | -9.8° | +2.6° |
| measured curve | -26.4° | +2.4° |

**Realistic suite** (21 cases: flat dashes with 0 and 5 kg, grass, marble, wet patches, grip drop, roots, ±5° slopes,
cross slope; the organisers' physics, the measured leg-actuator curve, Mahony attitude kp 0.5, the hardware
sensor-noise file, 5 ms action delays; seed 42):

| policy | safe cases | flat 8.5 dash: 100 m | flat dash best 2 s | mean best 2 s over the 16 dashes |
|---|---|---|---|---|
| **v5** | 21 / 21 | 14.96 s | 8.75 m/s | 7.43 m/s |
| v5 before | 21 / 21 | 15.04 s | 8.58 m/s | 7.43 m/s |
| v4 | 18 / 21 | 19.25 s | 7.89 m/s | 6.67 m/s |

**Drift over 100 m from a standing start** (the realistic suite's cases and sensing, each starting with the robot
standing still before the command; flat 8.5 dash, sideways offset and heading at the finish line, seeds 42 / 43):

| policy | 100 m | sideways offset | heading | safe cases |
|---|---|---|---|---|
| **v5** | 15.97 / 16.43 s | -2.2 / -5.7 m | +4.6° / +0.3° | 21 / 21, 21 / 21 |
| v5 before | 16.23 / 16.10 s | -1.4 / -6.7 m | +5.9° / -3.7° | 21 / 21, 20 / 21 |
| v4 | 21.17 / 21.47 s | -7.9 / -9.7 m | -11.4° / -12.1° | 20 / 21, 21 / 21 |

**Steep ramps** (the uphill cases of `testers/backtester/cases/slope_push.json`: 12 s from standing on the ramp, the realistic
sensing and motors of the gate; mean forward speed over the run, m/s, negative = slid back). "Without item 10" is the
tree without the steep-climb block.

| ramp, command | without item 10 | v5 before | v5 |
|---|---|---|---|
| 15° at 1 / 3 m/s | 0.88 / 2.40 | 2.56 / 2.40 | 2.51 / 2.41 |
| 20° at 1 / 3 m/s | 0.56 / 1.50 | 2.10 / 2.11 | 2.09 / 2.10 |
| 20° at 1 m/s with 5 / 10 kg | 0.70 / 0.79 | 1.97 / 1.84 | 1.97 / 1.84 |
| 25° at 1 / 3 m/s | -0.52 / -0.43 | 1.61 / -0.42 | 1.59 / -0.41 |
| 25° at 1 m/s with 5 / 10 kg | -0.46 / -0.41 | 1.47 / 1.33 | 1.46 / 1.32 |
| 25° at 1 m/s, low grip | -4.15 | -4.16 | -4.16 |
| 30° at 1 m/s | -0.97 | 0.56, **falls** (tilt over 70°) | 0.55, **falls** (70.05°) |

Downhill is unchanged: the block acts only uphill.

## Known limitations
- **Steep ramps:** tested only starting on the ramp, not driving onto one from flat ground, with one seed. 25° at 3 m/s
  and 25° on low grip still slide back, and 30° at 1 m/s tips just past 70° near the top, as before the fine-tunes.
- **Stairs are not climbed:** the robot stops at the first steps of 10 cm stairs, as before.
- **Drift at 8-9 m/s.** Under realistic sensor noise the gyro's z-bias random walk is not observable at speed; over
  five seeds cmd 8 ends 10.4 m off the line on average at 100 m (largest 13.1 m; before 7.7 / 11.7 m). The heading hold
  is off above 7.25 m/s, where Stride's nets hold heading themselves.
- **Roll at a sprint:** 17-20° at commands 8-9 on the gate, with heading errors up to 20°.
- **Speed tracking:** commands 6-7 give 5.94 / 6.73 m/s at friction 1.0 and 6.64 / 7.43 m/s at friction 0.5.
- **Brakes from 6 m/s** dip deeper than before on some seeds: 9.6° nose-down on average over five seeds, at most
  18.7° (before 7.5°, at most 10.7°).
- **Lower arena progress** than v4 (0.646 against 0.685 on the simulator motors).
- **The estimator only runs at a sprint.** Below 7 m/s the networks see the attitude filter's tilt, corrected for the
  calibrated gyro bias.
- **Gyro calibration needs a stand.** The bias is learned only while standing still with a zero command; a robot that
  starts moving at once runs on the uncorrected gyro.
- **The torque backstop is wide** (one plateau beyond the measured curve); torque spikes inside that window still reach
  the actuators.
- **Reverse is driven by the gallop,** which trained only down to -0.5 m/s.
- **The hole escape** gets out of the 14 cm pothole (gate above). v4's did not get out of the 20 and 24 cm ones; v5 was
  not tested on them.
- **Replacing a network** needs `final_policy/eqcheck.py` rerun, because the lazy ticks copy each network's heading filter
  (`final_policy/README.md`, "Lazy ticks"). The difference it prints should stay at the precision level (about 1e-3).
- **Sim only.** Nothing here has run on the real robot.

## Checksums (sha256)
- `final.pt` (v6): `53028f7493adf62919b715fbd4f3fb23da810a8311c18b8150f221c1f76f6c70`, made by
  `python -I final_policy/build.py <out>` then `python final_policy/optimize_pi.py <out>/final.pt submission/final.pt` (these bytes
  with torch 2.13; other torch versions give other bytes and the same actions, e.g. torch 2.11 gave the file timed on the
  Pi above). `python -I final_policy/build.py <out> --check submission/final.pt` rebuilds the plain tree from `final_policy/nets/` and
  prints max action difference 0 over 3,072 stateful steps.
- `final_weights.pt`: `2a7b842f8271cc34696ccf9c6130e7b507989ded98be202dbef3a810731d7caf`, the gallop's raw checkpoint (`gallop_chain/stages/18_low_action_std_exported_gallop`, `model_200`). `agent.yaml` is that stage's own.
- Latency: run `final.pt` with oneDNN off, 1 thread and `inference_mode` (`submission/load_low_latency.py`). On a Raspberry Pi 4 that took p50 from about 35 ms to 8.6 ms in the profiling in `testers/latency_tester/REPORT.md`. These settings live in the runner; they cannot be stored inside the TorchScript file.
