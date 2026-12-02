# IDH 18_low_action_std_exported_gallop (run name: I4_g)

v5's stage 18 (`gallop_chain/stages/18_low_action_std_exported_gallop/STAGE.md`) repeated on the IDH stage-17 checkpoint,
with IDH still on. As in v5's stage 18, the action std is capped at 0.28 (`XT_STD_MAX=0.28`) and the entropy bonus is
0.0005. The optimisation differs from v5's stage 18: the learning rate keeps the chain's adaptive-KL schedule from 1e-4
(`XT16_LR=1e-4`, the rate every stage from 16 on starts at, no `XT_LR`), where v5's stage 18 fixed it at 1e-7. Over the
201 iterations the schedule moved it between 1e-5 and 5e-5. The IDH head's torque error fell from 0.044 to 0.010.
`training_log.csv` reads 0.28 for the mean action std from the first iteration (columns: iteration, mean action std,
mean reward, episode length, velocity errors).

The deployed policy samples no noise: the export keeps the mean network only, so the std exists only during training.

- **Parent:** `17_tracking_knee_floor_exported_gallop/model_600.pt` (IDH), through
  `python gallop_chain/stages/18_low_action_std_exported_gallop/make_warm.py <IDH stage 17 model_600.pt> logs/warm/IDH17_600_lr4.pt 0.28 1e-4`
  (the same script as v5's stage 18; the IDH head under the key `idh` is kept as it is)
- **Code:** IDH stage 17's code (`gallop_chain/idh_stages/README.md`) + v5's stage-18 `code.patch` (the `XT_LR` knob, unset here)
- **Driver stage:** `it17_a` with 201 iterations, picked `model_200`, through `iterations/idh_run.py` (`XT_PY_ENTRY="iterations/idh_run.py iterations/train.py"`)
- **Run folder:** `2026-12-02_21-10-14_I4_g_it17_a`
- **Checkpoint:** `model_200.pt`, stored once as `submission/final_weights.pt` (`bash scripts/restore_copies.sh gallop_chain/` puts it back here), sha256 `7899b50764239f26da2924ccd7fdf1a73869f0fb340960df7d0571b1f70a4d1a`
- **Params:** `params/` (the run's own yaml; `agent.yaml` equals `submission/agent.yaml`, `deploy.yaml` equals v5's stage 16's and `env.yaml` equals IDH stage 17's, each stored once, `bash scripts/restore_copies.sh gallop_chain/` puts them back)
- **Export** (`policy/nets/gallop.pt`): stage 17's commands with this stage's `model_200.pt` and stage 13's params:

```bash
bash scripts/chain/idh_export.sh gallop_chain/idh_stages/18_low_action_std_exported_gallop/model_200.pt policy/nets/gallop.pt
```
  The same commands on v5's stage-18 `model_200` give v5's stage-18 `gallop.pt` exactly (max action difference 0), which checks the recipe.
- **Exact knobs** (as printed by the driver stage, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/IDH17_600_lr4.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=1.6 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1 XT10_YAW_RATE=1.0 XTI_MAHONY_KP=0.5 XTI_GBIAS=0.01 XT17_FAST_CMD=9.0 XTW_track_lin_vel_x=3.0 GATE_W_HEADDRIFT=-3.0 XTP_W_KNEE=-2.0 XTP_KNEE_MIN=0.13 XTW_track_lin_vel_x_lin=1.0 XT_STD_MAX=0.28 XT_ENTROPY=0.0005 XT16_LR=1e-4 XT_IDH=1 XT_IDH_RHO=0.02 XT_QUIET_OVERFLOW=1
```
