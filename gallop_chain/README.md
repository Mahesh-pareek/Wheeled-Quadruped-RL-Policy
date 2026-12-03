# Gallop chain: how the gallop inside `submission/final.pt` was trained

The gallop drives `submission/final.pt` from 3.05 to 6.5 m/s (`policy/README.md` has how it is combined with the other
networks). Eighteen stages, each warm-started from the one before, plus stage 19, a branch from stage 18 that is the gallop-band recovery network (`policy/nets/gallop_recovery.pt`, driving up to 5.75 m/s in version 6). Stages 01-03 learn the gallop on the legs alone;
stages 04-13 add the wheels and the rest of the training, with sideways tracking (`sideways_retrain/`); stages 14-17
fix its heading feature, train it on the robot's attitude filter and tighten its speed tracking; stage 18 holds its
training action noise below 0.3. Stage 18's checkpoint is `submission/final_weights.pt`, exported as `policy/nets/gallop.pt`. Speed bands v3 and v4 shipped stage 13.

Every stage folder in `stages/` holds the checkpoint it handed on (stage 18's is stored as `submission/final_weights.pt`), the
run's own `params/` (agent, env and deploy yaml), a `STAGE.md` with the exact settings, and, where the code differed
from this repository's, a `code.patch`. Seventeen stage files that equal another file of the repo (mostly `params/deploy.yaml`,
which changes only when the observation or action setup does) are stored once and listed in the repo root's
`COPIES.tsv`; `bash scripts/restore_copies.sh gallop_chain/` puts them back.

```
01_bound_from_scratch              [bound_sym]     legs only, from scratch: pair similarity -> transverse gallop, ~4 m/s
02_bound_to_gallop                 [gallop_ft]     + gallop_gap -> model_4200
03_yaw_tracking                    [gallop_yaw]    + command-relative yaw terms -> model_5500
04_wheels_freed_heading_features   [sg2_sfw]       chain: heading features, wheels freed, gallop + yaw terms on
05_hard_conditions_motor_limits    [sg2_it11b]     + hard conditions, motor-limit penalties
06_sprint_tilt_calf_limits         [sg2_it16c]     sprint stage, 20 deg tilt penalty, stronger calf limits
07_stiff_knee                      [sg2_stiffknee] knee band + swing share; removes the cmd >= 6.5 stall
08_speed_cap_7_sideways_tracking   [sg2_sk17]      fast cap to 7, lateral-velocity term, heading -4
09_calf_limits_and_anchor_removed  [sg2_skspeed]   calf/knee limits and parent anchor removed, cap 7 from the start
10_physics_2p5ms                   [sg2_skdt25]    same, at 2.5 ms physics / decimation 8
11_physics_2p5ms_continued         [sg2_skdt25b]   continuation
12_commands_up_to_8p5              [sg2_skcap85]   commands up to 8.5 m/s
13_pushes_1p6_exported_gallop      [sg2_skp16]     random pushes 1.1 -> 1.6 m/s; speed bands v3-v4's gallop
14_euler_yaw_rate_heading          [GE_a]          heading feature on the Euler yaw rate instead of body-z
15_speed_terms                     [SP_b]          progress / forward-tracking weights up, forward cap 7.5
16_mahony_tilt                     [SM_a]          projected gravity from a Mahony filter (kp 0.5) with gyro bias
17_tracking_knee_floor_exported_gallop [ST_a]      two-sided tracking to 9 m/s, heading-drift penalty, knee floor
18_low_action_std_exported_gallop  [V7_g]          action std capped at 0.28, fixed learning rate 1e-7 -> submission/final_weights.pt
19_gallop_band_recovery_exported_gallop_lo [GR_a] from stage 18: disturbed starts at 4-7 m/s, 150-300 N shoves -> policy/nets/gallop_recovery.pt
```

Stages 04-13 were first trained without sideways tracking, as speed bands v2's gallop chain (which went on to a
stage 14 with pushes up to 2.0 m/s). Those checkpoints are in no network's ancestry in `final.pt` and are not stored;
each `STAGE.md` ends with that run's name, run folder, checkpoint sha256 and how its `env.yaml` differed.

## Code
- **Stages 01-03** ran the legs-only trainer in `legs_only_trainer/` (a locked-wheel task, `xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0`). `legs_only_trainer/` is the code of stage 03; `stages/01_*/code.patch` and `stages/02_*/code.patch` turn it into the code of those stages.
- **Stages 04-13** ran `scripts/chain/chain_stage.sh` with the modules in `iterations/`. This repository has the code of stages 10-12. `stages/0[4-9]_*/code.patch` turn it into the code of each earlier stage, and `stages/13_*/code.patch` into the code of stage 13 (it only adds knobs that are off unless set).
- **Stages 14-18** ran the same driver. `stages/14_*/code.patch` applies to this repository's code on its own; `stages/15_*/code.patch` contains stage 14's changes and replaces it; `stages/16_*/code.patch` and `stages/17_*/code.patch` apply on top of 15 in that order (15, then 16, then 17, then 18). All new knobs are off unless set, so a later tree runs an earlier stage unchanged. Comments in the repo copies are shortened.
- **Sideways tracking**, stages 04-18: on top of the stage's code, `sideways_retrain/side_track.py` copied into `iterations/` and `sideways_retrain/side_track.patch` applied (`side_track_04.patch` for stage 04), with the `XTY_*` knobs from the stage's `STAGE.md` in the environment (`sideways_retrain/README.md`).
- Apply a patch from the repo root with `git apply <patch>`, and undo it with `git apply -R` (in reverse order) before applying another; remove `iterations/side_track.py` afterwards.

## Rebuilding a chain stage
From the repo root, in the project venv, with the stage's code in place. Stage 13, for example:

```bash
git apply gallop_chain/stages/13_pushes_1p6_exported_gallop/code.patch
cp gallop_chain/sideways_retrain/side_track.py iterations/
git apply gallop_chain/sideways_retrain/side_track.patch
export PYTHONPATH=$PWD DHAV_REPO=$PWD CHAIN_TAG=<tag> HARD=1 ZERO_WHEELS=1 GALLOP=1 MOTOR=1 CLEAR_KNOBS=XTC_W=-1.0
export XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1
export EXTRA_KNOBS=XTS=1+XTS_W_BAND=0+XTG_LAT=1+XT_W_HEADING=-4.0+XT10_X_MAX=8.5+XT_SPEED_X_START=8.5+XTM_W_CALFV=0+XTM_W_SAT=0+XT16_ANCHOR_W=0+XT_DT=0.0025+XT_PUSH_XY=1.6
bash scripts/chain/chain_stage.sh it17_a gallop_chain/stages/12_commands_up_to_8p5/model_2400.pt 4096 cuda:0 2401
```

The driver prints its full settings line (`[stage] knobs:`); each `STAGE.md` has the line the run printed, so a
rebuild can be compared with it directly. The `XTY_*` knobs are not part of that line; each `STAGE.md` lists them.

**Config checks:** a 2-iteration CPU run from this repository's code, without the `XTY_*` knobs, writes an `env.yaml`,
`agent.yaml` and `deploy.yaml` identical to the first (non-sideways) run's `params/` of stage 12, apart from the number
of envs and the iteration count; the sideways run's `env.yaml` differs from that only in the sideways terms listed in
each `STAGE.md`. The printed settings line also matches, apart from the anchor checkpoint path, which is unused at
`XT16_ANCHOR_W=0`.

## Packaging
`iterations/it10_heading/make_submission.py <model.pt> <params dir> <name> --sym 0 --vx 8.5` builds the gallop's
TorchScript policy (the heading-feature wrapper around the actor) and its deploy contract.
`stages/18_low_action_std_exported_gallop/STAGE.md` has the export from `submission/final_weights.pt` (with stage 13's
params, then `policy/hip_clamp.py` and `policy/euler_gallop.py`), which reproduces `policy/nets/gallop.pt` exactly;
`stages/17_tracking_knee_floor_exported_gallop/STAGE.md` has the same export of stage 17 (the previous `gallop.pt`).
`stages/13_pushes_1p6_exported_gallop/STAGE.md` has speed bands v3-v4's export of stage 13.
