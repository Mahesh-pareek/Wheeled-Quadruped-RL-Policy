# Sideways retrain: how the gallop in `submission/final.pt` was trained

The gallop chain's stages 04-13 (`gallop_chain/stages/`), re-run from the same stage 03 checkpoint
(`gallop_chain/stages/03_yaw_tracking/model_5500.pt`) with the sideways-velocity reward raised. Each stage ran the
original stage's code, driver and settings; the printed settings line of every stage matches the original's, so
each `STAGE.md` points to the original's line and lists only the sideways knobs. Folders are numbered like the
stages they re-run; the run name is in each `STAGE.md`.

```
04_wheels_freed_heading_features       [sg2_sfw]       = stages/04 + sideways tracking, hip tuck-in penalty
05_hard_conditions_motor_limits        [sg2_it11b]     = stages/05 + the same
06_sprint_tilt_calf_limits             [sg2_it16c]     = stages/06 + the same
07_stiff_knee                          [sg2_stiffknee] = stages/07 + the same
08_speed_cap_7_sideways_tracking   [sg2_sk17]      = stages/08 + the same
09_calf_limits_and_anchor_removed      [sg2_skspeed]   = stages/09 + sideways weight falling with the forward command
10_physics_2p5ms                       [sg2_skdt25]    = stages/10 + the same
11_physics_2p5ms_continued             [sg2_skdt25b]   = stages/11 + the same
12_commands_up_to_8p5                  [sg2_skcap85]   = stages/12 + raised weight only with a sideways command
13_pushes_1p6_exported_gallop          [sg2_skp16]     = stages/13 + the same -> submission/final_weights.pt
```

There is no re-run of stage 14 (pushes up to 2.0 m/s): stage 13's checkpoint is the gallop.

## The sideways knobs
`side_track.py` (this folder; it goes in `iterations/`) reads them from the environment. With none set it does nothing.

| knob | stages | what it does |
|---|---|---|
| `XTY_W=1.5` | 04-13 | weight of the sideways tracking terms (`track_lin_vel_y`, and `track_lin_vel_y_lin` where the env has it); stock 0.3 |
| `XTY_ENVS=0.2` | 04-13 | share of moving envs whose command gets a sideways part, ±U(0.2, range max), on top of their forward / yaw command |
| `XTY_W_HIP=-1.0` | 04-13 | weight of `joint_deviation_hip` (hip side joints away from the default) |
| `XTY_VSCALE=1.0:7.0:0.1` | 09-13 | both sideways terms x1 up to a forward command of 1 m/s, falling linearly to x0.1 at 7 m/s |
| `XTY_STOCK_STRAIGHT=1` | 12-13 | the raised weight applies only in envs with a sideways command (|vy| >= 0.1); the others keep the stock weight |

## Code
`side_track.py` goes in `iterations/`; `side_track.patch` adds the two lines at the start of `hard_conditions.apply`
that call it. For a stage, apply the original stage's `code.patch` (if it has one), copy `side_track.py` in, then
apply this patch; stage 04 uses `side_track_04.patch` instead, because its `hard_conditions.py` differs:

```bash
git apply gallop_chain/stages/13_pushes_1p6/code.patch
cp gallop_chain/sideways_retrain/side_track.py iterations/
git apply gallop_chain/sideways_retrain/side_track.patch
export PYTHONPATH=$PWD DHAV_REPO=$PWD CHAIN_TAG=<tag> HARD=1 ZERO_WHEELS=1 GALLOP=1 MOTOR=1 CLEAR_KNOBS=XTC_W=-1.0
export XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1
EXTRA_KNOBS=<the stage's, see gallop_chain/README.md> bash scripts/chain/chain_stage.sh it17_a <parent checkpoint> 4096 cuda:0 2401
```

Undo with `git apply -R` in reverse order and remove `iterations/side_track.py`.

## Export
`13_pushes_1p6_exported_gallop/STAGE.md`: `make_submission.py --sym 0 --vx 8.5`, then `policy/hip_clamp.py ... 25`
(hip side-joint targets held to ±25°). The result equals `policy/nets/gallop.pt` (max action difference 0).
