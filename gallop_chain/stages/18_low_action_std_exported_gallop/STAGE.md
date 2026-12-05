# 18_low_action_std_exported_gallop (run name: V7_g)

Stage 17's gallop trained on with its action noise held below 0.3. The training log's `Mean action std` (rsl_rl: the mean
over the 16 actions of the Gaussian's std, clamped to its range) read 0.57-0.79 over stages 14-17, whose recipe capped it
at 0.9 (`XT_STD_MAX=0.9`) with an entropy bonus of 0.002. This stage keeps stage 17's rewards and conditions and changes
only the optimisation: std capped at 0.28 (`XT_STD_MAX=0.28`), entropy bonus 0.0005, and a fixed learning rate of 1e-7
(`XT_LR=1e-7` switches the adaptive-KL schedule off, `code.patch`; `XT16_LR=1e-7` sets the rate, which
`initial_iterations/it16_sprint/register.py` otherwise sets to 1e-4 for every later stage). The warm start is stage 17's
checkpoint with every std clamped to 0.28 and the optimizer's rate set to 1e-7 (`make_warm.py`), so the log reads 0.28
from the first iteration (`training_log.csv`: iteration, mean action std, mean reward, episode length, velocity errors).
The weights stay close to stage 17's: the largest change of any weight in the exported net is 0.000098.
Exported as `final_policy/nets/gallop.pt`. The same run at 1e-6 (largest change 0.00096) held std 0.28 as well but
lost about 0.4 m/s at a 7 m/s command (five seeds on the realistic gate) and dipped deeper braking from 6 m/s; at 1e-7 the
command-7 speed matches stage 17's.

The deployed policy samples no noise: the export keeps the mean network only, so the std exists only during training.

- **Parent:** 17_tracking_knee_floor_exported_gallop/model_600.pt, through
  `python gallop_chain/stages/18_low_action_std_exported_gallop/make_warm.py <stage 17 model_600.pt> logs/warm/STa600_lr7.pt 0.28 1e-7`
- **Code:** stage 17's code + `code.patch` (the `XT_LR` knob in `initial_iterations/it10_heading/rl.py`; off unless set). Apply the patches of stages 15-17 first.
- **Driver stage:** `it17_a` with 201 iterations, picked `model_200`
- **Run folder:** `2026-12-02_03-40-23_V7_g_it17_a`
- **Checkpoint:** `model_200.pt`, stored once as `submission/final_weights.pt` (`bash scripts/restore_copies.sh gallop_chain/` puts it back here), sha256 `2a7b842f8271cc34696ccf9c6130e7b507989ded98be202dbef3a810731d7caf`
- **Params:** `params/overrides.yaml` (the run's own settings as differences from stage 17; `python gallop_chain/restore_params.py 18` writes the full files here; the rebuilt `agent.yaml` equals `submission/agent.yaml`)
- **Export** (`final_policy/nets/gallop.pt`): stage 17's commands with this stage's `model_200.pt` and stage 13's params (`python gallop_chain/restore_params.py 13` first):

```bash
python initial_iterations/it10_heading/make_submission.py gallop_chain/stages/18_low_action_std_exported_gallop/model_200.pt \
  gallop_chain/stages/13_pushes_1p6_exported_gallop/params gallop --sym 0 --vx 8.5
python final_policy/hip_clamp.py submissions/final/gallop <hc dir> 25
python final_policy/euler_gallop.py <hc dir> <eu dir> 1.0 1.5
python initial_iterations/it10_heading/strip_debug.py <eu dir>/policy.pt final_policy/nets/gallop.pt
```
  The result equals `final_policy/nets/gallop.pt` (max action difference 0). The same commands on stage 17's `model_600` give the previous
  `gallop.pt` exactly (max action difference 0), which checks the recipe.
- **Exact knobs** (as printed by the driver stage, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/STa600_lr7.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=1.6 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1 XT10_YAW_RATE=1.0 XTI_MAHONY_KP=0.5 XTI_GBIAS=0.01 XT17_FAST_CMD=9.0 XTW_track_lin_vel_x=3.0 GATE_W_HEADDRIFT=-3.0 XTP_W_KNEE=-2.0 XTP_KNEE_MIN=0.13 XTW_track_lin_vel_x_lin=1.0 XT_STD_MAX=0.28 XT_ENTROPY=0.0005 XT_LR=1e-7 XT16_LR=1e-7
```
