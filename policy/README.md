> **Version 10:** the middle band (2.8-6.5 m/s) is driven by two new networks, `trot_2p8_to_6_ms.pt` (forward command
> below 5.9 m/s, through a command map) and `gallop_6_to_6p5_ms.pt` (from 6.0 m/s); `gallop_recovery_4p75_to_5p5_ms.pt` is
> no longer used. All new settings are in `trot_gallop.json`, which `tree.py` reads as its defaults (emptied to `{}`, the
> tree is version 9 again). See `../submission/MODEL_CARD.md` and `../trot_gallop_chain/README.md`.
> **Version 9:** the two gallop networks and the two Stride networks are the round 5.1 (hand-over trained) versions. The Stride
> files are named for their version 9 band (`stride_robust_6_to_6p25_ms.pt`, `stride_sprint_above_6p25_ms.pt`): the fast branch now runs from 6.0 m/s and the sprint
> drives alone from 6.25 m/s up (`policy/tree.py`).
> **Version 7:** `gallop_3_to_6p5_ms.pt`, `gallop_recovery_4p75_to_5p5_ms.pt`, `slow_rolling_below_3_ms.pt`, `slow_shove_recovery_below_3_ms.pt`, `stride_robust_above_7_ms.pt` and `stride_sprint_above_7p5_ms.pt` are wheel-limited
> fine-tunes, and the wheel clip in `clamp_consts.json` and `deploy.yaml` is +-33 rad/s. See `../wheel_limit_chain/README.md`.
> The rest of this file describes version 6, whose tree is unchanged.

# policy: everything that makes `submission/final.pt`

`final.pt` is 12 trained networks (`nets/`) joined by switching rules that hold no trained weights (`blocks.py`). `tree.py` shows the whole tree in one place and holds every number it uses (`SETTINGS`). Each network is stored once, in `nets/` and inside `final.pt`; where the tree uses a network twice (the gallop also fills Stride's nominal slot, the shove net also drives the hole escape) the second copy shares the first one's weights.

```
final.pt
└─ Clamp: torque backstop on the measured actuator curve, window widened by one plateau (cap 2.0), wheel speeds
   │      extrapolated 1.25 steps ahead, inner policy isolated ................. off: {"clamp_on": false}
 └─ RiseRamp: a rising forward command climbs at 2.5 m/s^2 to 3 m/s, holds 0.5 s, then goes straight on ... off: {"rise_ramp_on": false}
  └─ TiltFix: learned tilt estimate in place of the IMU filter's, blended in from 7 to 7.5 m/s ... nets/tilt_est.pt; off: {"tilt_fix_on": false}
   └─ GyroCal: standstill gyro-bias calibration, Mahony tilt correction (tilt_kp), wheel-odometry bias tracking below 3.05 m/s ... off: {"gyro_cal_on": false}
    └─ Unstick: hole escape (wheels stalled 2 s, body still -> back up 0.8 s, charge with nets/slow_shove_recovery_below_3_ms.pt) ... off: {"unstick_on": false}
     └─ HeadHold: no-leak heading + lateral hold on the turn command up to 7.25 m/s, released after a shove ... off: {"head_hold_on": false}
      └─ SpeedBands: gallop for 3.05-6.5 m/s (hand-back 2.8 / 6.0), outer elsewhere and for reverse / pose; turn in place on the gallop
         steep uphill (ground slope from body pitch + wheel positions): gallop from 12 deg with a forward command of at least
         4 m/s, body held parallel to the ramp while it climbs; above 5 m/s the gallop keeps driving there, command capped at 5
         (slope_cmd_max); not started on stairs ... off: {"speed_bands": {"slope_on_deg": 99}}
       ├─ gallop slot = CmdSplit: recovery net up to 5.75 m/s, gallop from 6.25 m/s, smoothstep between ... off: {"gallop_split_on": false}
       │  ├─ lo ................................................. nets/gallop_recovery_4p75_to_5p5_ms.pt (gallop chain stage 19, gallop-band recovery)
       │  └─ hi ................................................. nets/gallop_3_to_6p5_ms.pt (gallop chain stage 18)
       └─ outer = BrakeRamp (6 m/s^2, no span limit) > InputClip > SlowOrStride (slow below 3.05, Stride above 3.5, reverse < -0.5, pose)
          ├─ SlowNet
          │  ├─ calm .............................................. nets/slow_rolling_below_3_ms.pt  (rolling slow net to 4 m/s)
          │  └─ shove, only while the gyro reports a shove ......... nets/slow_shove_recovery_below_3_ms.pt (the same, trained under force shoves)
          └─ StrideRetry > StrideV3
             ├─ base = nominal (below terrain_low, reverse, pose) .. nets/gallop_3_to_6p5_ms.pt (stride_nominal_net; weights shared)
             ├─ robust (terrain_low .. terrain_high and up) ........ nets/stride_robust_6_to_6p25_ms.pt (robust recipe from the gallop)
             ├─ sprint (blended in from 7 to 7.5 m/s; gate off) .... nets/stride_sprint_above_6p25_ms.pt (gallop sprint, calf free)
             ├─ recovery (above 7 m/s while the sprint guard trips) . nets/stride_recovery.pt
             └─ grip (min of these; low grip caps robust's speed) .. nets/stride_grip_*.pt
```

**Tilt estimate.** The networks were trained on the true tilt; on the robot it comes from an IMU attitude filter that
leans under acceleration (Mahony kp 0.5: 11.7° mean, 22° max error on an 8.5 m/s dash), and the sprint net slows down when
it sees that lean. `TiltFix` runs `nets/tilt_est.pt` every step (a 64-unit GRU that corrects the filter's gravity from the
observation history) and, from a forward command of 7 m/s (fully from 7.5), gives the networks its last six estimates in
place of the filter's six projected-gravity frames. `multi_net_policy_training/tilt_estimator/` has the data, training and
why it stays off below 7 m/s. `--variant '{"tilt_fix_on": false}'` removes it.

**Gyro calibration.** A real gyro reads a small rate at rest (the hardware noise file: 0.01-0.02 rad/s plus a random
walk). The robust and sprint nets' heading filters integrate the yaw rate with a 20 s time constant, so an uncorrected
bias settles as a false heading error of 20 x the bias (0.02 rad/s -> 23°) and they steer it out. `GyroCal` averages the
gyro (1 s time constant) while the robot stands still (all commands zero, no pose command, legs still, |gyro| < 0.3
rad/s) and subtracts that bias from all six gyro frames; the bias is kept across resets. The robot has to stand still
for about a second before it moves. Two corrections ride on the same bias: the IMU filter (Mahony, kp 0.5, no integral term)
settles with its gravity tilted by bias/kp, about 1.6° for a typical x/y bias, and the slow net leans into that false tilt;
`tilt_kp 0.5` rotates the gravity frames back (off in TiltFix's band, whose estimate is already bias-free). Below 3.05 m/s
the yaw bias is also tracked from wheel odometry (`odo_k`, time constant `odo_tau` 3 s). `--variant '{"gyro_cal_on": false}'` removes all of it.

**Brake ramp.** A brake that starts above 2.5 m/s lowers the forward command the outer policy sees at 6 m/s² with no
span limit (`brake_ramp` in `SETTINGS`). Version 3 used 3 m/s² with a 2.4 m/s span, so a brake from 8.5 m/s cut Stride's
command to 2.4 m/s in one step and Stride switched nets at full speed; on the measured motor curve that ended in a
self-collision 0.28 s after the brake. `--variant '{"brake_ramp": {"decel": 3.0, "span": 2.4}}'` restores it.

**Hole escape.** `Unstick` wraps the whole tree. When the wheel rim speed stays below max(0.15, 0.5 x min(command, 2))
m/s under a forward command for 2 s with the body still (gyro under 0.5 rad/s), it backs up at -1.5 m/s for 0.8 s, then
charges with the shove net at a 4 m/s command until the wheels turn freely (1.2 m/s for 0.5 s) or 4 s pass. Sideways
and turn commands are kept. `--variant '{"unstick_on": false}'` removes it.

**Speed-up ramp.** `RiseRamp` wraps everything below the clamp. A rising forward command reaches the tree at 2.5 m/s²
up to 3 m/s and stays there 0.5 s, so the slow net settles before the gallop's band starts just above it; above 3 m/s it
goes straight to the command (`rate_hi` 99). Brakes, reverse and out-of-range commands pass unchanged.
`--variant '{"rise_ramp_on": false}'` removes it.

**Bands.** The slow nets drive below 3.05 m/s (they roll on their wheels up to 3 m/s), the gallop from 3.05 to 6.5 m/s
(hand-back below 2.8 / 6.0), Stride above. In the gallop's band a falling command lowers the band speed at 2 m/s² so a
brake does not switch nets at once. A turn-in-place command (|yaw| ≥ 0.3 rad/s at |forward| < 0.5 m/s, held 0.3 s) also
goes to the gallop, its yaw command raised by an integral of the gyro's yaw-rate error (gain 1.5, capped at ±1.5 rad/s).

**Heading hold.** The gallop and Stride nets keep their own heading filters, but those leak (time constants of 20 s or
less), so a slow wander is forgotten and the robot keeps the new heading. `HeadHold`, inside `Unstick`, integrates the
heading error (Euler yaw rate) and a sideways estimate with no leak while the robot drives straight forward above 0.5 m/s,
and adds -3.0 ψ - 0.12 y (clipped to ±0.8 rad/s) to the turn command. It aims at the gallop's measured sideslip angle
(`slip_v` / `slip_deg`) and is off above 7.25 m/s (`hi_scale` 0, Stride holds heading itself there). After a shove,
a roll above 13°, a roll rate above 4.5 rad/s or a yaw rate 0.8 rad/s off the command, its output is zero until 1 s of
calm, then ramps back over 1 s (`dist_on`; without that gate it doubled the arena's self-collisions under shoves). A
sideways or turn command, a stop or an episode start resets it. `--variant '{"head_hold_on": false}'` removes it.

**Torque clamp.** `Clamp` wraps the tree: for each leg joint the PD target is held so the torque at the newest joint
position and speed stays inside the measured actuator curve (braking side mirrored, knee x2 torque and /2 speed for the
linkage) widened by one plateau (`cap` 2.0), so it only cuts large excursions; wheels at the simulator's law
(`wheel_cap` 1.0), with the wheel speed extrapolated 1.25 policy steps ahead (`predict`). The inner policy is isolated: it
sees its own last raw actions, not the clamped ones. `--variant '{"clamp_on": false}'` removes it.

**Lazy ticks.** Most networks carry a heading filter, so a net whose output is unused this step cannot just be skipped:
its filter would go stale. `blocks.lazy` wraps each one so that, when its parent marks it unused, only the filter update
runs (copied from the net's own TorchScript wrapper). The gallop outside its band, the slow nets, the nominal
nets, recovery and the escape net tick this way. Stride v3's sprint-confidence classifiers are not part of the tree: they are
only read when a sprint-confidence threshold is 0 or more, and both are -1. The scalar logic around the nets (heading filters,
Stride's guards, `GyroCal`, `backfilled`, `SpeedBands`) reads the observation and its state once per step into plain numbers
instead of one-element tensors (about 1,700 operations per step instead of 3,800). It runs in double precision, so actions
differ from running every net by at most about 1e-3; one step takes about 0.85 ms on one laptop thread (`torch.no_grad()`). A wrapper `blocks.lazy` does not recognise falls back to `LazyAny`, which runs the whole net (always exact). **If a
network is replaced or retrained with a different heading filter, its tick copy can go stale without any error:** build
the tree once as it is and once with `blocks.lazy` returning `LazyAny(net)` for every net, and run
`python policy/eqcheck.py <exact final.pt> <lazy final.pt>` (varied commands 0-9 m/s, brake, turn in place, sideways,
reverse, pose, gyro and tilt spikes; prints the largest action difference, which must stay near 1e-3, and the latency).

**Gallop-band recovery net (version 6).** Between 4 and 7 m/s the gallop drove alone, with no recovery net (Stride's
works only above 7 m/s), and most falls under shoves on the measured motor curve came from forward commands of 5-7 m/s.
`nets/gallop_recovery_4p75_to_5p5_ms.pt` is the gallop trained on from disturbed starts at 4-7 m/s and 150-300 N shoves (gallop chain stage 19).
It falls far less at 5-6 m/s but runs about 0.7 m/s under a 7 m/s command. `CmdSplit` lets one of the two drive at a
time, chosen by the newest forward command with hysteresis: the recovery net from 4.75 to 5.5 m/s, the gallop at 5.75 m/s
and above and below 4.25 m/s (so a curb at 4 m/s is taken as in version 5), the current choice kept in between. A brake
(the command more than 1 m/s below its six-frame maximum) gives the gallop the slot at once for 1.5 s; other changes
cross-fade over 0.2 s. The net whose output is unused only ticks its heading filter. `--variant '{"gallop_split_on": false}'`
removes it.

**Band deceleration and shoved turns (version 6).** In the gallop's band a falling command lowers the band speed at
3 m/s² below 6 m/s (version 5: 2), so a brake hands back to the outer policy sooner; above 6 m/s it stays at 2 m/s²
(`decel_hi`, `decel_split`), because a brake from sprint speed with a top-heavy payload tipped nose-down far more often at 3. And a shove during a turn in place now releases
the turn latch: the slow nets' own shove detector (`SlowNet`) is copied into `SpeedBands`; while it reports a shove the
turn goes to the slow nets and their shove net instead of the gallop, and for 0.5 s after the turn command reverses the
detector ignores its yaw term (on a clean reversal the gyro lags the command). `--variant '{"speed_bands": {"decel": 2.0,
"shove_turn_release": false}}'` restores version 5.

**Heavy-load brake (version 6).** `SpeedBands` keeps a 100-step buffer of eight statistics of the newest observation frame
while the forward command is constant and at least 4 m/s, scores them against an unloaded per-command baseline and latches
a load flag above a fixed threshold (all constants are in `blocks.py`). With the flag set, a brake lowers the band speed at
`load_decel` (2 m/s²), from the wheels' rolling speed + `load_wheel_margin` when lower, and the gallop slot sees that ramp
instead of the step; the outer policy sees it too below band speed `load_outer_below` (3.05 m/s). The window starts
`load_settle` steps after a command change and the threshold is raised by `load_thr_add`. `--variant '{"speed_bands": {"load_gate": false}}'`
removes it.

## Rebuild
From the repo root, in the project venv:
```bash
python -I policy/build.py /tmp/out --check submission/final.pt
```
It writes `/tmp/out/final.pt` and `deploy.yaml` and prints the largest action difference from the shipped file over 3,072 stateful steps (commands 0-9 m/s with reverse, sideways, turn, pose and gyro-shove segments): 0.

The shipped `submission/final.pt` is that build passed through `optimize_pi.py` for the Raspberry Pi 4B:
```bash
python policy/optimize_pi.py /tmp/out/final.pt submission/final.pt
python policy/eqcheck.py /tmp/out/final.pt submission/final.pt     # max |diff| 0
```
It stores each dense weight matrix with at least 128 inputs with 8 unused floats at the end of every row (same
coefficients and shapes; the padded stride avoids a slow matrix-multiply path on the Pi's CPU), freezes the graph with
`reset()` kept, and drops redundant full-tensor slices. Same actions; on the Pi 4B p99 35 ms instead of 47 ms and 4.7 % of
steps over 20 ms instead of about 23 % (`submission/MODEL_CARD.md`). The bytes depend on the torch version. `--variant '<json>'` overrides any entry of `SETTINGS`.

## The networks
| file | parameters | what it is | trained in |
|---|---|---|---|
| `gallop_3_to_6p5_ms.pt` | 357k | transverse gallop on the legs with driven wheels, sideways tracking; gallop chain stage 18 (`submission/final_weights.pt`): heading feature on the Euler yaw rate, trained on the Mahony filter's tilt, two-sided speed tracking to 9 m/s, knee floor, then 200 iterations with the training action std at 0.28; hips held to ±25° | `gallop_chain/stages/` (stages 01-18) |
| `gallop_recovery_4p75_to_5p5_ms.pt` | 357k | gallop-band recovery net: stage 18's gallop trained 600 iterations from disturbed starts at 4-7 m/s (tilt up to 20°, angular kicks, sideways slide), 150-300 N shoves with 0-0.08 s rise, tilt penalty from 12°, body floor 0.30 m, on the measured motor curve; action std 0.28; hips held to ±25° | `gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/` |
| `slow_rolling_below_3_ms.pt` | 357k | the sideways slow net taught to roll on its wheels, with a posture guard (knees, pitch, body height) and a hip tuck-in penalty, its rolling band raised to 4 m/s so it rolls at a 3 m/s command, then 200 iterations with the training action std at 0.28; hips held to ±25° | `multi_net_policy_training/slow_net_sideways/` (stages 08-10, 12) |
| `slow_shove_recovery_below_3_ms.pt` | 357k | the calm net's stage-10 checkpoint trained 600 more iterations under 100-300 N force shoves on the trunk, then 200 with the training action std at 0.28; drives during shoves and in the hole escape | `multi_net_policy_training/slow_net_sideways/` (stages 11, 13) |
| `stride_robust_6_to_6p25_ms.pt` | 357k | Stride v3's robust recipe started from the sideways gallop; hips held to ±25°; heading filter as trained (20 s, Euler yaw rate) | `multi_net_policy_training/gallop_robust/` |
| `stride_sprint_above_6p25_ms.pt` | 357k | Stride v3's sprint recipe from the sideways gallop, calf free; hips held to ±25°; speed bands v3's net, heading filter as trained (20 s, Euler yaw rate) | `multi_net_policy_training/gallop_sprint/` |
| `stride_recovery.pt` | 357k | Stride's recovery expert: blended in above 7 m/s while the sprint guard (tilt, gyro or attitude-filter innovation) trips; its confidence trigger is off | `multi_net_policy_training/stride_v3/` |
| `stride_grip_{0,1,2}.pt` | 17k each | grip classifiers | same |
| `tilt_est.pt` | 32k | tilt estimator: 64-unit GRU + correction head on the IMU filter's gravity (round 3) | `multi_net_policy_training/tilt_estimator/` |

The six actors keep a heading filter and have `reset()`, and so does the tilt estimator (its GRU state); the classifiers are stateless. `nets/SHA256SUMS` lists the checksums.

**Where the Stride files come from.** Stride v3 was released as one TorchScript mixture of 11 networks; `blocks.StrideV3` re-implements its arbitration with the options it was released with (joined back, the 11 networks gave the release's actions exactly, 4,800 stateful steps, max difference 0). This tree keeps the four it runs: recovery and the three grip classifiers, as released, plus robust and sprint, which were retrained (`gallop_robust/`, `gallop_sprint/`). The control actor (the gallop takes its slot) and the three sprint-confidence classifiers (never read with both thresholds at -1) are not shipped.

**Exports.** Each actor file is an export of a training checkpoint (gallop stage params: run `python gallop_chain/restore_params.py` first):
```bash
# gallop: gallop_chain/stages/18_low_action_std_exported_gallop/STAGE.md, "Export" (stage 13's params, then hip_clamp, euler_gallop.py, strip_debug)
python initial_iterations/it10_heading/make_submission.py submission/final_weights.pt gallop_chain/stages/13_pushes_1p6_exported_gallop/params gallop --sym 0 --vx 8.5
# gallop_lo: gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/STAGE.md, "Export" (same steps as the gallop)
python initial_iterations/it10_heading/make_submission.py gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/model_600.pt gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/params gallop_lo --sym 0 --vx 8.5
D=multi_net_policy_training/slow_net_sideways
python initial_iterations/it10_heading/make_submission.py $D/12_low_action_std_exported_slow_calm/model_200.pt $D/12_low_action_std_exported_slow_calm/params slow --add_gI 12 --vx 7.0
python initial_iterations/it10_heading/make_submission.py $D/13_low_action_std_exported_slow_shove/model_200.pt $D/13_low_action_std_exported_slow_shove/params shove --add_gI 12 --vx 7.0
# stride_robust: multi_net_policy_training/gallop_robust/01_robust_from_sideways_gallop_exported_stride_robust/STAGE.md, "Export"
# stride_sprint: multi_net_policy_training/gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint/STAGE.md, "Export"
```
Each writes `submissions/final/<name>/policy.pt` (the Stride exports write `<dir>/final.pt`). For gallop, gallop_lo, slow, shove, stride_robust and stride_sprint, `python policy/hip_clamp.py <export dir> <out> 25` follows; the gallop and gallop_lo then go through `python policy/euler_gallop.py <hip-clamped dir> <out> 1.0 1.5` (its heading feature fed the Euler yaw rate, as trained from stage 14 on), and the gallop, gallop_lo and slow nets through `initial_iterations/it10_heading/strip_debug.py` (TorchScript debug members removed; outputs unchanged) to give the files in `nets/` (each checked: max action difference 0). The `slow_shove_02_final` export of the previous shove net (hh400) is in that folder's README. `stride_robust_above_7_ms.pt`, `stride_sprint_above_7p5_ms.pt` and `tilt_est.pt` (`python multi_net_policy_training/tilt_estimator/export.py multi_net_policy_training/tilt_estimator/checkpoints/round3_e2.pt <file>`) were then copied without their TorchScript debug members and with every `.pkl` member rewritten by `pickletools.optimize` (unused memo entries dropped, because a memo byte pair can match a term of the identity scan); outputs identical over 2,048 stateful steps. Rebuild difference 0.0 for all six.

**Heading-filter settings.** The robust and sprint nets trained with a heading feature that integrates the Euler yaw rate (from the gyro and the projected gravity) with a 20 s time constant. Version 4 exported both with the export defaults (body-z gyro, 4 s), so their heading input missed the turn their gait's coupled pitch and roll cause: on flat ground at a steady 8.5 m/s command, the heading drifted -9.8° in 15 s on the simulator motors and -26.4° on the measured curve. With the trained settings: +2.6° and +2.4°.

## Files
| file | what |
|---|---|
| `blocks.py` | the switching blocks; each wraps networks and keeps its own state |
| `tree.py` | the tree above and `SETTINGS` |
| `build.py` | builds and checks `final.pt` |
| `hip_clamp.py` | wraps an exported policy so the four hip side-joint targets stay within ±<deg> of the default |
| `clamp_consts.json` | gains, scales and motor law the clamp needs; `clamp_consts.py` regenerates it identically from the simulator |
| `euler_gallop.py` | the gallop export's last step: heading feature on the Euler yaw rate |
| `optimize_pi.py` | the Raspberry Pi 4B step after `build.py` (row-padded dense weights, frozen graph; same actions) |
| `eqcheck.py` | steps two policies on the same varied observations; largest action difference and latency |
| `training/` | checkpoints and settings of the previous shove net (hh400) (`slow_shove_01_retrained_current_robot`, `slow_shove_02_final`); no longer in `final.pt`, kept because the tilt estimator's training data was collected with speed bands v4, which used it (`multi_net_policy_training/tilt_estimator/data_policies.sh`) |
