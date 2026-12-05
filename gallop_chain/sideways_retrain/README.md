# Sideways tracking: the code added to the gallop chain's stages 04-13

Stages 04-13 in `gallop_chain/stages/` ran their stage's own code, driver and settings plus the sideways tracking
here, with the sideways-velocity reward raised. This folder holds that addition; each stage's `STAGE.md` lists the
`XTY_*` knobs it ran with. `side_track.py` is also used by the sideways slow net
(`multi_net_policy_training/slow_net_sideways/`).

## The sideways knobs
`side_track.py` (it goes in `initial_iterations/`) reads them from the environment. With none set it does nothing.

| knob | stages | what it does |
|---|---|---|
| `XTY_W=1.5` | 04-13 | weight of the sideways tracking terms (`track_lin_vel_y`, and `track_lin_vel_y_lin` where the env has it); stock 0.3 |
| `XTY_ENVS=0.2` | 04-13 | share of moving envs whose command gets a sideways part, ±U(0.2, range max), on top of their forward / yaw command |
| `XTY_W_HIP=-1.0` | 04-13 | weight of `joint_deviation_hip` (hip side joints away from the default); stock -0.1 |
| `XTY_VSCALE=1.0:7.0:0.1` | 09-13 | both sideways terms x1 up to a forward command of 1 m/s, falling linearly to x0.1 at 7 m/s |
| `XTY_STOCK_STRAIGHT=1` | 12-13 | the raised weight applies only in envs with a sideways command (|vy| >= 0.1); the others keep the stock weight |

## Code
`side_track.py` goes in `initial_iterations/`; `side_track.patch` adds the two lines at the start of `hard_conditions.apply`
that call it. For a stage, apply the stage's `code.patch` (if it has one), copy `side_track.py` in, then apply this
patch; stage 04 uses `side_track_04.patch` instead, because its `hard_conditions.py` differs.
`gallop_chain/README.md` has the full commands for a stage. Undo with `git apply -R` in reverse order and remove
`initial_iterations/side_track.py`.
