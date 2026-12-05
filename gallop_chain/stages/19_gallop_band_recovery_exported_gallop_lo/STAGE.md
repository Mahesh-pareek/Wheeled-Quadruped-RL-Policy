# 19_gallop_band_recovery_exported_gallop_lo (run name: GR_a)

A recovery version of stage 18's gallop for the 4-7 m/s band. The tree had a recovery network only above 7 m/s (Stride's),
and on the hardware-strength leg motors most falls in the stress tests came from forward commands between 5 and 7 m/s.
This stage keeps stage 18's rewards and conditions and adds:

- **Disturbed starts** (`initial_iterations/recover_start.py`, `XTR_*`): half of the episode resets start already disturbed at gallop
  speed. The base drives forward at 4-7 m/s with the wheels spinning to match, rolled and pitched by up to 20 deg each, with
  angular-rate kicks up to 2.5 rad/s about all three axes and a sideways slide up to 1 m/s. It gets a forward command of 3-7 m/s
  for 3-5 s, then the normal command sampling resumes.
- **Force shoves of 150-300 N** every 1.5-3 s, with a rise time of 0-0.08 s (`XTH_SHOVE_RISE`, a trapezoid force ramp in
  `initial_iterations/hard_conditions.py`), so the net sees both instant and ramped pushes.
- **Tilt penalty** from 12 deg (`XTG_TILT_DEG=12`, weight -10) and a **body floor** of 0.30 m (`XTP_HMIN=0.30`, weight -2).
- **Hardware-strength leg motors** in training (`LEGS_BENCH_MOTOR=1`, `initial_iterations/bench_motor.py`: the bench-measured
  leg-actuator curve).
- An anchor to the parent's actions (weight 1.0, falling to 0.3 over 400 iterations), action std capped at 0.28, entropy 0.0005,
  adaptive learning rate from 1e-4.

Exported as `final_policy/nets/gallop_lo.pt`. In the tree it drives the gallop band up to a forward command of 5.75 m/s, and
stage 18's gallop (`final_policy/nets/gallop.pt`) drives from 6.25 m/s, with a smoothstep blend between (`CmdSplit` in
`final_policy/blocks.py`). Alone, this net cut falls at commands of 5-6 m/s from 63 to 15 in the stress tests (seed 42,
hardware-strength motors), but runs about 0.7 m/s under a 7 m/s command (6.05 vs 6.72 m/s on flat ground), so it hands
over to the gallop before 6.25 m/s. Its motor usage on the flat-ground speed tests is at or below stage 18's.

- **Parent:** 18_low_action_std_exported_gallop/model_200.pt (`submission/final_weights.pt` of version 5), through
  `python gallop_chain/stages/18_low_action_std_exported_gallop/make_warm.py <stage 18 model_200.pt> logs/warm/gallop18_lr4.pt 0.28 1e-4`
- **Code:** `code.patch` against this repository's `initial_iterations/` (adds `recover_start.py`, `brake_start.py` (off here),
  `bench_motor.py`, `posture_guard.py`; `hard_conditions.py` gains the shove rise time and the hooks). Every new knob is off unless set.
- **Driver stage:** `it17_a` with 601 iterations, 4096 environments, picked `model_600`
- **Run folder:** `2026-12-03_01-56-28_GR_a_it17_a`
- **Checkpoint:** `model_600.pt`, sha256 `7d5e72a761776674b1ac77fe404398bb5449ae362bfbc0b4c2607de73cbf4760`
- **Params:** `params/overrides.yaml` (the run's own agent/env/deploy yaml, stored as differences; `python gallop_chain/restore_params.py 19` writes the full files here)
- **Training log:** `training_log.csv` (iteration, mean action std (0.28 throughout), mean reward, episode length, velocity errors)
- **Export** (`final_policy/nets/gallop_lo.pt`): stage 18's commands with this stage's checkpoint and params (`python gallop_chain/restore_params.py 19` first):

```bash
python initial_iterations/it10_heading/make_submission.py gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/model_600.pt \
  gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/params gallop_lo --sym 0 --vx 8.5
python final_policy/hip_clamp.py submissions/final/gallop_lo <hc dir> 25
python final_policy/euler_gallop.py <hc dir> <eu dir> 1.0 1.5
python initial_iterations/it10_heading/strip_debug.py <eu dir>/policy.pt final_policy/nets/gallop_lo.pt
```
  The same commands on stage 18's `model_200` give `final_policy/nets/gallop.pt` exactly (max action difference 0), which checks the recipe.
- **Exact knobs** (as printed by the driver stage, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/gallop18_lr4.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=1.6 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1 XT10_YAW_RATE=1.0 XTI_MAHONY_KP=0.5 XTI_GBIAS=0.01 XT17_FAST_CMD=9.0 XTW_track_lin_vel_x=3.0 GATE_W_HEADDRIFT=-3.0 XTP_W_KNEE=-2.0 XTP_KNEE_MIN=0.13 XTW_track_lin_vel_x_lin=1.0 XT_STD_MAX=0.28 XT_ENTROPY=0.0005 XT16_LR=1e-4 XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.5 XT16_ANCHOR_ITERS=400 XTR_FRAC=0.5 XTH_SHOVE=150:300 XTH_SHOVE_EVERY=1.5:3 XTH_SHOVE_RISE=0:0.08 XTG_TILT=1 XTG_TILT_DEG=12 XTG_W_TILT=-10.0 XTP_W_HFLOOR=-2.0 XTP_HMIN=0.30 LEGS_BENCH_MOTOR=1 XT16_ANCHOR_FLOOR=0.3
```
