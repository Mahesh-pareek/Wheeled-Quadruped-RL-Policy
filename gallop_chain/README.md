# Gallop chain

How the gallop was trained: 19 stages, each warm-started from a checkpoint of the one before.

## What it produces
- **Stage 18, the gallop** (`stages/18_low_action_std_exported_gallop/model_200.pt`; `submission/final_weights.pt` in versions 5-9). `wheel_limit_chain/` retrains it under the wheel-speed
  cap into `final_policy/nets/gallop_3_to_6p5_ms.pt`, the gallop band (3.05-6.5 m/s) of the earlier trees. In `final.pt` it now
  fills only the Stride branch's nominal slot (reverse, pose, below its terrain band).
- **Stage 19, the gallop-band recovery**, a branch from stage 18. `wheel_limit_chain/` retrains it into
  `final_policy/nets/gallop_recovery_4p75_to_5p5_ms.pt` (4.75-5.5 m/s in the earlier trees). `final.pt` keeps it but does not
  use it: the trot now holds that band (`trot_gallop_chain/`).

## Flow
```
01 bound from scratch (legs only) → 02 bound → gallop → 03 yaw tracking
→ 04 wheels freed + heading features → 05 hard conditions, motor limits → 06 sprint, tilt / calf limits
→ 07 stiff knee → 08 speed cap 7, sideways → 09 calf limits, anchor off → 10-11 physics 2.5 ms
→ 12 commands to 8.5 → 13 pushes 1.6 → 14 heading from Euler yaw rate → 15 speed terms → 16 Mahony tilt
→ 17 tracking, knee floor → 18 low action noise  ⇒  gallop (→ wheel_limit_chain → gallop_3_to_6p5_ms.pt)
                                └→ 19 gallop-band recovery  ⇒  (→ wheel_limit_chain → gallop_recovery_4p75_to_5p5_ms.pt)
```

## Iterations
| stage | warm start | the one change | iterations | checkpoint |
|---|---|---|---|---|
| 01_bound_from_scratch | from scratch | legs only, wheels locked; front/rear pair-similarity reward → transverse gallop at 3-5 m/s | resumed runs to 3999 | `model_3999.pt` |
| 02_bound_to_gallop | 01 | `gallop_gap` reward (trailing foot lands ~40 ms after its mate), speed cap up to 8 | resumed to 4200 | `model_4200.pt` |
| 03_yaw_tracking | 02 | command-relative yaw terms | resumed to 5500 | `model_5500.pt` |
| 04_wheels_freed_heading_features | 03 | wheels freed, heading-feature network, sideways tracking from here on | 501 | `model_500.pt` |
| 05_hard_conditions_motor_limits | 04 | hard conditions (weak motors, low grip, payloads, self-clearance), motor-limit penalties | 601 | `model_600.pt` |
| 06_sprint_tilt_calf_limits | 05 | sprint stage, 20° tilt penalty, stronger calf limits | 1501 | `model_1500.pt` |
| 07_stiff_knee | 06 | knee band + swing share; removes the stall at commands ≥ 6.5 | 800 | `model_799.pt` |
| 08_speed_cap_7_sideways_tracking | 07 | speed cap 5.5 → 7, lateral-velocity term, heading −4 | 2401 | `model_2400.pt` |
| 09_calf_limits_and_anchor_removed | 08 | calf / knee limits and the parent anchor removed, cap 7 from the start | 2401 | `model_2400.pt` |
| 10_physics_2p5ms | 09 | 2.5 ms physics, decimation 8 (policy still 50 Hz) | 1201 | `model_1200.pt` |
| 11_physics_2p5ms_continued | 10 | continuation, same settings | 2401 | `model_2400.pt` |
| 12_commands_up_to_8p5 | 11 | commands up to 8.5 m/s | 2401 | `model_2400.pt` |
| 13_pushes_1p6_exported_gallop | 12 | random pushes up to 1.6 m/s (was 1.1) | 2401 | `model_2400.pt` |
| 14_euler_yaw_rate_heading | 13 | heading feature from the Euler yaw rate instead of the body-z gyro | 1201 | `model_1200.pt` |
| 15_speed_terms | 14 | progress / forward-tracking weights up, forward cap 7.5 | 601 | `model_600.pt` |
| 16_mahony_tilt | 15 | projected gravity from a Mahony filter (kp 0.5) with gyro bias | 601 | `model_600.pt` |
| 17_tracking_knee_floor_exported_gallop | 16 | two-sided tracking to 9 m/s, heading-drift penalty, knee floor | 601 | `model_600.pt` |
| 18_low_action_std_exported_gallop | 17 | action std capped at 0.28, fixed learning rate 1e-7 | 201 | `model_200.pt` (`submission/final_weights.pt` in versions 5-9) |
| 19_gallop_band_recovery_exported_gallop_lo | 18 | disturbed starts at 4-7 m/s, 150-300 N shoves | 601 | `model_600.pt` |

Each stage folder holds its checkpoint, `STAGE.md` (parent, run folder, sha256s and the exact settings it printed),
`params/overrides.yaml` and, where its code differed from this repository's, `code.patch`.

## Settings: `params_base/` + `params/overrides.yaml`
`params_base/` holds the full `agent.yaml`, `env.yaml` and `deploy.yaml` of stage 01, and `env_wheels_freed.yaml` (stage
04's `env.yaml`; freeing the wheels changes ~950 lines). For each of a stage's three files, `params/overrides.yaml` gives
what it is built from (a base file or an earlier stage's file), the settings that changed, the diff and the sha256 of the
result.

```bash
python gallop_chain/restore_params.py            # write every stage's params/{agent,env,deploy}.yaml, check each sha256
python gallop_chain/restore_params.py 13         # one stage
python gallop_chain/restore_params.py --check    # check only, write nothing
python gallop_chain/restore_params.py --clean    # remove the written files
```
The rebuilt files are byte-identical to the ones each run wrote; git ignores them.

## Code
- **Stages 01-03** ran the legs-only trainer in `legs_only_trainer/` (the code of stage 03); `stages/01_*/code.patch` and
  `stages/02_*/code.patch` turn it into the code of those stages.
- **Stages 04-19** ran `scripts/chain/chain_stage.sh` with the modules in `initial_iterations/`. This repository has the code of
  stages 10-12; each other stage's `code.patch` turns it into that stage's code. Stage 14's applies on its own; stage 15's
  includes it, and the patches of 16, 17 and 18 apply on top of 15's in that order (`STAGE.md` says which). New knobs are off unless set, so a later tree runs an earlier stage unchanged.
- **Sideways tracking**, stages 04-19: `sideways_retrain/side_track.py` copied into `initial_iterations/` and
  `sideways_retrain/side_track.patch` applied (`side_track_04.patch` for stage 04), with the `XTY_*` knobs from the
  stage's `STAGE.md` (`sideways_retrain/README.md`).
- Apply a patch from the repo root with `git apply <patch>`; undo it with `git apply -R` before applying another.

## Train one stage
From the repo root, in the project venv. Stage 13, for example:

```bash
python gallop_chain/restore_params.py 13
git apply gallop_chain/stages/13_pushes_1p6_exported_gallop/code.patch
cp gallop_chain/sideways_retrain/side_track.py initial_iterations/
git apply gallop_chain/sideways_retrain/side_track.patch
export PYTHONPATH=$PWD CHAIN_TAG=<tag> HARD=1 ZERO_WHEELS=1 GALLOP=1 MOTOR=1 CLEAR_KNOBS=XTC_W=-1.0
export XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1
export EXTRA_KNOBS=XTS=1+XTS_W_BAND=0+XTG_LAT=1+XT_W_HEADING=-4.0+XT10_X_MAX=8.5+XT_SPEED_X_START=8.5+XTM_W_CALFV=0+XTM_W_SAT=0+XT16_ANCHOR_W=0+XT_DT=0.0025+XT_PUSH_XY=1.6
bash scripts/chain/chain_stage.sh it17_a gallop_chain/stages/12_commands_up_to_8p5/model_2400.pt 4096 cuda:0 2401
```
The driver prints its full settings line (`[stage] knobs:`); each `STAGE.md` has the line its run printed, and the
`params/` the run writes can be compared with the restored files.

## Export
`initial_iterations/it10_heading/make_submission.py <model.pt> <params dir> <name> --sym 0 --vx 8.5` builds the gallop's
TorchScript policy and its deploy contract (restore the stage's params first). `stages/18_*/STAGE.md` and
`stages/19_*/STAGE.md` have the full export commands, which reproduce their exported nets exactly.
