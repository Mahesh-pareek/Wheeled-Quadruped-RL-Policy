# policy: everything that makes `submission/final.pt`

**Default unchanged.** An optional [Stride stability v1](stride_stability_v1/README.md) is available for separate evaluation. Its files do not replace `submission/final.pt`; the tree below still describes the default.

`final.pt` is 15 trained networks (`nets/`) joined by switching rules that hold no trained weights (`blocks.py`). `tree.py` shows the whole tree in one place and holds every number it uses (`SETTINGS`). Each network is stored once; nothing in the repo duplicates it.

```
final.pt
└─ TiltFix: learned tilt estimate in place of the IMU filter's, blended in from 7 to 7.5 m/s ... nets/tilt_est.pt
 └─ GyroCal: standstill gyro-bias calibration
  └─ Unstick: hole escape (wheels stalled 2 s with the body still -> back up 0.8 s, charge with nets/slow_shove.pt)
   └─ SpeedBands: gallop for 2.5-6.5 m/s (hand-back below 2.2 / 6.0), outer elsewhere and for reverse / pose
     ├─ gallop ................................................ nets/gallop.pt (sideways-tracking gallop)
     └─ outer = BrakeRamp (6 m/s^2) > InputClip > SlowOrStride (slow below 2.5 m/s, Stride above 3.0, reverse, pose)
        ├─ SlowNet
        │  ├─ calm .............................................. nets/slow_calm.pt (rolling slow net, hip tuck penalised)
        │  └─ shove, only while the gyro reports a shove ......... nets/slow_shove.pt
        └─ StrideRetry > StrideV3
           ├─ PoseControl
           │  ├─ nominal: reverse, and below terrain_low ......... nets/gallop.pt (stride_nominal_net)
           │  └─ pose: crouch / pitch / roll commands ............ nets/stride_pose.pt
           ├─ robust: from terrain_low up ........................ nets/stride_robust.pt (robust recipe from the gallop)
           ├─ sprint: blended in from 7 to 7.5 m/s, gate off ..... nets/stride_sprint.pt (sprint trained from the gallop)
           ├─ recovery: off (threshold -1) ....................... nets/stride_recovery.pt
           ├─ sprint confidence (unused while the gate is off) ... nets/stride_sprint_conf_*.pt
           └─ grip (minimum; low grip caps robust's speed) ....... nets/stride_grip_*.pt
```

**Tilt estimate.** The networks were trained on the true tilt; on the robot it comes from an IMU attitude filter that
leans under acceleration (Mahony kp 0.5: 11.7° mean, 22° max error on an 8.5 m/s dash), and the sprint net slows down when
it sees that lean. `TiltFix` runs `nets/tilt_est.pt` every step (a 64-unit GRU that corrects the filter's gravity from the
observation history) and, from a forward command of 7 m/s (fully from 7.5), gives the networks its last six estimates in
place of the filter's six projected-gravity frames. `outer_policy_training/tilt_estimator/` has the data, training and
why it stays off below 7 m/s. `--variant '{"tilt_fix_on": false}'` removes it.

**Gyro calibration.** A real gyro reads a small rate at rest (the hardware noise file: 0.01-0.02 rad/s plus a random
walk). The robust and sprint nets' heading filters integrate the yaw rate with a 20 s time constant, so an uncorrected
bias settles as a false heading error of 20 x the bias (0.02 rad/s -> 23°) and they steer it out. `GyroCal` averages the
gyro (1 s time constant) while the robot stands still (all commands zero, no pose command, legs still, |gyro| < 0.3
rad/s) and subtracts that bias from all six gyro frames; the bias is kept across resets. The robot has to stand still
for about a second before it moves. `--variant '{"gyro_cal_on": false}'` removes it.

**Brake ramp.** A brake that starts above 2.5 m/s lowers the forward command the outer policy sees at 6 m/s² with no
span limit (`brake_ramp` in `SETTINGS`). Version 3 used 3 m/s² with a 2.4 m/s span, so a brake from 8.5 m/s cut Stride's
command to 2.4 m/s in one step and Stride switched nets at full speed; on the measured motor curve that ended in a
self-collision 0.28 s after the brake. `--variant '{"brake_ramp": {"decel": 3.0, "span": 2.4}}'` restores it.

**Hole escape.** `Unstick` wraps the whole tree. When the wheel rim speed stays below max(0.15, 0.5 x min(command, 2))
m/s under a forward command for 2 s with the body still (gyro under 0.5 rad/s), it backs up at -1.5 m/s for 0.8 s, then
charges with the shove net at a 4 m/s command until the wheels turn freely (1.2 m/s for 0.5 s) or 4 s pass. Sideways
and turn commands are kept. `--variant '{"unstick_on": false}'` removes it.

No torque clamp by default. `--variant '{"clamp_on": true}'` wraps the tree in `Clamp` (measured actuator curve, braking
side mirrored, wheels at 0.9 of the simulator's law).

## Rebuild
From the repo root, in the project venv:
```bash
python -I policy/build.py /tmp/out --check submission/final.pt
```
It writes `/tmp/out/final.pt` and `deploy.yaml` and prints the largest action difference from the shipped file over 3,072 stateful steps (commands 0-9 m/s with reverse, sideways, turn, pose and gyro-shove segments): 0. `--variant '<json>'` overrides any entry of `SETTINGS`.

## The networks
| file | parameters | what it is | trained in |
|---|---|---|---|
| `gallop.pt` | 357k | transverse gallop on the legs with driven wheels, sideways tracking; `submission/final_weights.pt` exported, hips held to ±25° | `gallop_chain/stages/` |
| `slow_calm.pt` | 357k | the sideways slow net taught to roll on its wheels up to 3 m/s, with a posture guard (knees, pitch, body height) and a hip tuck-in penalty; hips held to ±25° | `outer_policy_training/slow_net_sideways/` (stages 08-09) |
| `slow_shove.pt` | 357k | hh400: spikepush600 re-run on the current `dhav1w.xml`, then 400 more iterations with heading-hold -4.0. On its own it falls on wet marble, so it drives only during shoves | `policy/training/slow_shove_01_retrained_current_robot/`, `policy/training/slow_shove_02_final/` |
| `stride_nominal.pt` | 357k | Stride v2's control actor; not used by default (`stride_nominal_net` puts the gallop in its slot) | `outer_policy_training/stride_v3/` |
| `stride_pose.pt` | 357k | Stride's pose expert | same |
| `stride_robust.pt` | 357k | Stride v3's robust recipe started from the sideways gallop; hips held to ±25°; heading filter as trained (20 s, Euler yaw rate) | `outer_policy_training/gallop_robust/` |
| `stride_sprint.pt` | 357k | Stride v3's sprint recipe from the sideways gallop, calf free; hips held to ±25°; speed bands v3's net, heading filter as trained (20 s, Euler yaw rate) | `outer_policy_training/gallop_sprint/` |
| `stride_recovery.pt` | 357k | Stride's recovery expert (switched off in this build) | `outer_policy_training/stride_v3/` |
| `stride_sprint_conf_{0,1,2}.pt` | 17k each | sprint-confidence classifiers | same |
| `stride_grip_{0,1,2}.pt` | 17k each | grip classifiers | same |
| `tilt_est.pt` | 32k | tilt estimator: 64-unit GRU + correction head on the IMU filter's gravity (round 3) | `outer_policy_training/tilt_estimator/` |

The five actors keep a heading filter and have `reset()`, and so does the tilt estimator (its GRU state); the classifiers are stateless. `nets/SHA256SUMS` lists the checksums.

**Where the Stride files come from.** Stride v3 was released as one TorchScript mixture. `split_stride.py split` cuts it into the 11 files above, and `blocks.StrideV3` re-implements its arbitration with the options it was released with. Joined back, they give the release's actions exactly (4,800 stateful steps, max difference 0); `split_stride.py join` writes that joined file. This build replaces `stride_robust.pt` and `stride_sprint.pt` (the latter since speed bands v3), so the join of today's `nets/` is not the release.

**Exports.** Each actor file is an export of a training checkpoint:
```bash
python iterations/it10_heading/make_submission.py submission/final_weights.pt gallop_chain/stages/13_pushes_1p6_exported_gallop/params gallop --sym 0 --vx 8.5
python iterations/it10_heading/make_submission.py policy/training/slow_shove_02_final/model_400.pt policy/training/slow_shove_02_final/params hh400 --add_gI 12 --vx 7.0
python iterations/it10_heading/make_submission.py outer_policy_training/slow_net_sideways/09_hip_tuck_exported_slow_calm/model_400.pt outer_policy_training/slow_net_sideways/09_hip_tuck_exported_slow_calm/params slow --add_gI 12 --vx 7.0
# stride_robust: outer_policy_training/gallop_robust/01_robust_from_sideways_gallop_exported_stride_robust/STAGE.md, "Export"
# stride_sprint: outer_policy_training/gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint/STAGE.md, "Export"
```
Each writes `submissions/final/<name>/policy.pt` (the Stride exports write `<dir>/final.pt`). For gallop, slow, stride_robust and stride_sprint, `python policy/hip_clamp.py <export dir> <out> 25` then gives the file in `nets/`; for hh400, `iterations/it10_heading/strip_debug.py` does. `stride_robust.pt`, `stride_sprint.pt` and `tilt_est.pt` (`python outer_policy_training/tilt_estimator/export.py outer_policy_training/tilt_estimator/checkpoints/round3_e2.pt <file>`) were then copied without their TorchScript debug members and with every `.pkl` member rewritten by `pickletools.optimize` (unused memo entries dropped, because a memo byte pair can match a term of the identity scan); outputs identical over 2,048 stateful steps. Rebuild difference 0.0 for all six.

**Heading-filter settings.** The robust and sprint nets trained with a heading feature that integrates the Euler yaw rate (from the gyro and the projected gravity) with a 20 s time constant. Version 4 exported both with the export defaults (body-z gyro, 4 s), so their heading input missed the turn their gait's coupled pitch and roll cause: on flat ground at a steady 8.5 m/s command, the heading drifted -9.8° in 15 s on the simulator motors and -26.4° on the measured curve. With the trained settings: +2.6° and +2.4°.

## Files
| file | what |
|---|---|
| `blocks.py` | the switching blocks; each wraps networks and keeps its own state |
| `tree.py` | the tree above and `SETTINGS` |
| `build.py` | builds and checks `final.pt` |
| `split_stride.py` | splits / joins Stride v3 |
| `hip_clamp.py` | wraps an exported policy so the four hip side-joint targets stay within ±<deg> of the default |
| `clamp_consts.json` | gains, scales and motor law the clamp needs; `clamp_consts.py` regenerates it identically from the simulator |
| `training/` | checkpoints and settings of the two slow nets trained for this policy (`slow_shove_01_retrained_current_robot`, `slow_shove_02_final`) |
