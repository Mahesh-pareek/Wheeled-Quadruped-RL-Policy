# Gallop chain: how the gallops were trained

`stages/` is the original gallop chain: fourteen stages, each warm-started from the one before. The gallop in
`submission/final.pt` (`policy/nets/gallop.pt`) comes from `sideways_retrain/`, which re-ran stages 04-13 from stage
03's checkpoint with sideways tracking added; it takes each stage's settings and code from the matching folder in
`stages/` (`sideways_retrain/README.md`). The original chain's own result, stage 14, was the gallop of speed bands v2.

Stages 01-03 hold the checkpoint they handed on (stage 03's `model_5500.pt` starts the sideways retrain). Stages 04-14
keep only their recipe: their checkpoints are in no network's ancestry in `final.pt` and are not stored; each
`STAGE.md` still gives the checkpoint's sha256. Every stage folder has the run's own `params/` (agent, env and deploy yaml), a `STAGE.md` with the exact settings, and, where the code differed from this branch, a `code.patch`. Twelve stage files that equal another file of the repo (mostly `params/deploy.yaml`, which changes only when the observation or action setup does) are stored once and listed in the repo root's `COPIES.tsv`; `bash scripts/restore_copies.sh gallop_chain/` puts them back.

```
01_bound_from_scratch              [bound_sym] legs only, from scratch: pair similarity -> transverse gallop, ~4 m/s
02_bound_to_gallop                      [gallop_ft] + gallop_gap -> model_4200
03_yaw_tracking                       [gallop_yaw] + command-relative yaw terms -> model_5500
04_wheels_freed_heading_features   [it10_sfw] chain: heading features, wheels freed, gallop + yaw terms on
05_hard_conditions_motor_limits    [it11_b] + hard conditions, motor-limit penalties
06_sprint_tilt_calf_limits         [it16_c] sprint stage, 20 deg tilt penalty, stronger calf limits
07_stiff_knee                      [stiffknee] knee band + swing share; removes the cmd >= 6.5 stall
08_speed_cap_7_sideways_tracking        [it17_a] fast cap to 7, lateral-velocity term, heading -4
09_calf_limits_and_anchor_removed  [speed] calf/knee limits and parent anchor removed, cap 7 from the start
10_physics_2p5ms                   [dt25] same, at 2.5 ms physics / decimation 8
11_physics_2p5ms_continued         [dt25b] continuation
12_commands_up_to_8p5              [cap85] commands up to 8.5 m/s
13_pushes_1p6                      [push16] random pushes 1.1 -> 1.6 m/s
14_pushes_2p0_exported_gallop               [push16to20] random pushes 1.6 -> 2.0 m/s  -> submission/final_weights.pt
```

## Code
- **Stages 01-03** ran the legs-only trainer in `legs_only_trainer/` (a locked-wheel task, `xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0`). `legs_only_trainer/` is the code of stage 03; `stages/01_*/code.patch` and `stages/02_*/code.patch` turn it into the code of those stages.
- **Stages 04-14** ran `scripts/chain/chain_stage.sh` with the modules in `iterations/`. This branch has the code of stages 10-12. `stages/0[4-9]_*/code.patch` turn it into the code of each earlier stage, and `stages/13_*/code.patch` and `stages/14_*/code.patch` into the code of the two later ones. Those two only add knobs that are off unless set, but stage 14's code also has a payload bug, described in its `STAGE.md`.
- Apply a patch from the repo root with `git apply gallop_chain/stages/<stage>/code.patch`, and undo it with `git apply -R` before applying another.

## Rebuilding a chain stage
From the repo root, in the project venv:

```bash
export PYTHONPATH=$PWD DHAV_REPO=$PWD CHAIN_TAG=<tag> ZERO_WHEELS=1 EXTRA_KNOBS="<see below>"
bash scripts/chain/chain_stage.sh <driver stage> <parent checkpoint> 4096 cuda:0 <iterations>
```

The driver prints its full settings line (`[stage] knobs:`); each `STAGE.md` has the line the original run printed, so a rebuild can be compared with it directly. The final stage's settings (apply `stages/14_pushes_2p0_exported_gallop/code.patch` first):

```
stage it17_a, parent stages/13_pushes_1p6/model_2400.pt, 1201 iterations,
EXTRA_KNOBS=XTS=1+XTS_W_BAND=0+XTG_LAT=1+XT_W_HEADING=-4.0+XT10_X_MAX=8.5+XT_SPEED_X_START=8.5+XTM_W_CALFV=0+XTM_W_SAT=0+XT16_ANCHOR_W=0+XT_DT=0.0025+XT_PUSH_XY=2.0
```

Stage 13 is the same with parent `stages/12_commands_up_to_8p5/model_2400.pt`, 2401 iterations and `XT_PUSH_XY=1.6`, after its own patch. Those parent checkpoints are not stored; a rebuild trains each stage from the one before, starting at stage 03's `model_5500.pt`.

**Config checks:** a 2-iteration CPU run from this branch's code writes an `env.yaml`, `agent.yaml` and `deploy.yaml` identical to the stage's own `params/`, apart from the number of envs and the iteration count. This was checked for stage 12 (no patch) and stage 14 (its patch applied). The printed settings line also matches, apart from the anchor checkpoint path, which is unused at `XT16_ANCHOR_W=0`.

## Packaging
`iterations/it10_heading/make_submission.py <model.pt> <params dir> <name> --sym 0 --vx 8.5` builds the gallop's TorchScript policy (the heading-feature wrapper around the actor) and its deploy contract. For this branch's gallop, `sideways_retrain/13_pushes_1p6_exported_gallop/STAGE.md` has the export from `submission/final_weights.pt`, which reproduces `policy/nets/gallop.pt` exactly.
