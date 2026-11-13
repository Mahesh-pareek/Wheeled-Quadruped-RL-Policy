# Legs-only stage 1: run history and how to reproduce each run

Task id `xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0`, built by `register.py` on top of the shared
`phase1-highspeed` recipe. **No shared file (`xterra_loco/`, `scripts/`) was edited.**

> **Stage 2 (v9+)** runs unlock the wheels and are the first whose speeds transfer to the real robot. Launch with `STAGE=2 WARM_START=<stage-1 model> LEGS_X_CEIL=<m/s> ...`.

> **Read this first.** Until commit `legs-only-v8` this code was one working copy edited in place and
> nothing was committed, so the source of the earlier runs was not saved. This file reconstructs each
> run from its logged settings. Runs started after the snapshot change (launcher v8) also carry their
> exact code in `logs/code_snapshots/<RUN_NAME>/<hash>/` (task files, `knobs.txt`, and a SHA-256
> manifest of the shared code).

Every run is stage 1: **the wheels are locked** (armature 20 on the wheel DOFs, wheel action scale 0). That
is a deliberate physics deviation. A stage-1 policy's speed does not transfer to the real robot, and the
shared evaluator must be run through `scripts/python-locked` (see `wheel_lock.py`).

## What changed between versions

| Version | Change |
|---|---|
| v1 | Wheel action scale 0 with the stock wheel actuator (a viscous brake, kd 0.5); flat terrain; Adaptive Command Scheduling; tracking-based speed curriculum |
| v2 | **Wheel armature 20** (the real fix for v1: the brake drag grew with speed); paper smoothness weights (action_rate −0.01, smoothness −0.005); tracking `std_min` 0.5; `feet_air_time` reward; reverse command −0.5, lateral ±0.5; yaw tracking 0.5, lateral tracking 0.3 |
| v3 | Speed-curriculum promote threshold 0.20 to **0.28** |
| v4 | **Self-collision ON** (`conaffinity=1`), four wheel-pair contact sensors, penalty −1.0 |
| v5 | `LEGS_TERRAIN=mixed` (flat + uneven to 10 cm, terrain curriculum); `LEGS_LIMIT_PEN=1` (joint-stop, joint-speed and torque-reserve penalties) |
| v6 | `LEGS_YAW_FIX=1`: yaw tracking back to 1.0, `yaw_rate` (w_z squared), `yaw_hold` (gated abs), `abad_mirror` |
| v7 | Yaw terms measured from the **commanded** yaw (`LEGS_YAW_REL=1`); 25-minute chunks (`CHUNK_SECONDS`); crash-safe resume by exact checkpoint name |
| v8 | Per-run code snapshot at launch |
| v9 | **Stage 2: wheels unlocked.** New task `…-LegsOnly-Dhav1w-Phase2` (`STAGE=2`): stock wheel armature (0.01) and stock wheel action scale (5.0); everything else as stage 1. Warm-start from a stage-1 model (same 16-D action, 360-D obs). `wheel_air_dwell` / `wheel_contact_cycles` stay off unless `LEGS_S2_WHEEL_REWARDS=1`. Logs go to `logs/.../phase2/`. Needs no `python-locked` shim: the shared evaluator already builds the stock wheel |

v2's changes are now permanent defaults with no switch, which is why v1 and v2dbg cannot be reproduced.

## Runs

"Reproduce" gives the environment variables to set with the code at tag `legs-only-v8` or later
(unlisted knobs at their defaults: `LEGS_SELF_COLLISION=1`, `LEGS_TERRAIN=flat`, `LEGS_LIMIT_PEN=0`,
`LEGS_YAW_FIX=0`, `LEGS_WHEEL_ARMATURE=20`).

| Run | Reproduce | Reproducible? |
|---|---|---|
| `legs_a` (v1) | not possible | **No.** Stock wheel actuator and the v1 reward set are gone. Crashed (NaN) at about iteration 680; never moved. |
| `legs_v2dbg` | approx `LEGS_SELF_COLLISION=0` | **Approximately.** Promote threshold 0.20 is not a knob. 800 iterations. |
| `legs_v3` | `LEGS_SELF_COLLISION=0` | **Yes.** Killed at iteration 1302. |
| `legs_v4` | defaults | **Yes.** 4000 iterations, 1 crash-restart. |
| `legs_v4hi` | `LEGS_SELFCOLL_W=-10` | **Yes.** |
| `legs_v5mix` | `LEGS_TERRAIN=mixed` | **Yes.** |
| `legs_v5lim` | `LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15` | **Yes.** 4 crash-restarts. |
| `legs_v6scratch` | v5lim + `LEGS_YAW_FIX=1 LEGS_W_YAWRATE=-0.5 LEGS_W_YAWHOLD=-1.5 LEGS_W_ABAD=-0.5` | **Yes.** Yaw terms measured from zero. 3 crash-restarts. |
| `legs_v6w4` | v6scratch + `LEGS_X_MIN=4.0 WARM_START=<v4 model_3999>` and run name `legs_v6w4` | **Yes, but** the run name selects the command-relative yaw terms (`_YAW_REL_RUNS` in `register.py`). |
| `legs_v6w5` | as v6w4 with `LEGS_X_MIN=3.0 WARM_START=<v5lim model_3999>` | same caveat |
| `legs_v7w4` | as v6w4 with `LEGS_YAW_REL=1 CHUNK_SECONDS=1500`, 3000 iterations | **Yes.** 5 time-limited chunks. |
| `legs_v7w5` | as v6w5 with `LEGS_YAW_REL=1 CHUNK_SECONDS=1500` | **Yes.** |

## What was measured (flat ground, shared evaluator through the wheel-lock shim)

| Run | Peak speed | Self-contact | Calves at torque bound | Knees past hard stop | Yaw at speed |
|---|---|---|---|---|---|
| v1 `model_600` | 0.0 m/s | n/a | n/a | n/a | n/a |
| v2dbg `model_400` | about 2.0 | not measured | not measured | not measured | not measured |
| v3 `model_1000` | 4.71 | **9.6% of steps** | 73% | 4 of 4 (-88 mrad) | not measured |
| v4 final | 5.85 | 0.0% | 72-76% | 3 of 4 (-85 to -90 mrad) | weaves, RMS 1.4-1.6 rad/s |
| v4hi final | 5.76 | 0.0% | 61-79% | 4 of 4 | weaves, RMS 1.2-1.6 |
| v5lim final | 4.89 | 0.0% (0 mm wheel clearance) | 25-61% | **0 of 4** (+40 to +182) | steady + bias, +14 to +42 deg per 5.5 s |
| v6scratch `model_3700` | 4.86 | 0.0% | 33-58% | 1 of 4 (-20 mrad) | small drift, RMS 0.15-0.22; **does not turn or sidestep on the spot** |
| v6w4, v6w5, v7w4, v7w5 | trained to iteration 2999; **not yet evaluated** | | | | |

Not tested at all: stairs (v4 `model_500` made no progress), real hardware, 10 kg payload and 250 N push for
anything but `v6scratch model_2400` and `model_3700` (no falls).

## Where the files are

- Training writes to `legs_only/logs/him_rsl_rl/mjlab/dhav1w/phase0/<timestamp>_<run>/`
  (a run that crash-restarted or ran in chunks is spread over several timestamped folders; the newest
  `model_*.pt` across them is the latest).
- In this repo: `checkpoints/v6w5_model_2999.pt` with `checkpoints/v6w5_params/` (the start of the it21b chain), and its
  warm start `checkpoints/v5lim_model_3999.pt` with `checkpoints/v5lim_params/`.
- Always keep a checkpoint's `params/` folder next to it: `env.yaml` carries the wheel armature the
  evaluator needs to reproduce the locked wheel.
- Speed-limit and toppling note: `docs/speed_limit/`.


## Stage-2 iterations of 2026-11-06 (wheels free)

Code added: `stage2_rewards.py` v1 (new), `register.py` v13 (imports it; stage-2-only knobs below),
the launcher v8 (forwards the new knobs).  Stage 1 and all earlier runs are unchanged by default.

| Iteration | Parent | Knobs (all with `STAGE=2`) |
|---|---|---|
| legs-only v8 student-teacher | none: student from scratch; teacher = locked v6w5 `model_2999` (frozen) | `LEGS_TEACHER=<v6w5 model_2999.pt> LEGS_W_TEACH=-1.0 LEGS_TEACH_DECAY_ITERS=3000`, 5000 iterations, v5lim/v6 scratch settings |
| legs-only v9 direct free-wheel | locked v6w5 `model_2999` (warm start) | `WARM_START=<v6w5>`, lower speed floor |
| legs-only v10 wheel-spin penalty | locked v6w5 `model_2999` (warm start) | as v9 plus `LEGS_W_WHEELSPIN=<negative>` |

`teacher_leg_match` charges the student the squared difference between its 12 leg actions and the
teacher's for the same observation (teacher's wheel joint-velocity and wheel last-action inputs zeroed,
since it trained with locked wheels).  Verified on CPU: the term is 0 when the student copies the teacher.
