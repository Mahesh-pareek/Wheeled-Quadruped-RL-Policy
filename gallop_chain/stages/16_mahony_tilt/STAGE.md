# 16_mahony_tilt (run name: SM_a)

With the realistic sensors (a Mahony attitude filter, kp 0.5, instead of the true tilt) stage 15 lost the gallop band:
cmd 4/5 gave 3.0/3.7 m/s and over 20 m of drift. This stage trains on the same filter: the actor's projected gravity
comes from a Mahony filter run on the simulated IMU (`XTI_MAHONY_KP=0.5`) with a gyro bias of up to 0.01 rad/s
(`XTI_GBIAS=0.01`). Nothing else changed.

- **Parent:** 15_speed_terms/model_600.pt
- **Code:** stage 15's code + `code.patch` (the Mahony filter in `initial_iterations/imu_robust.py`). Apply stage 15's patch first, then `git apply gallop_chain/stages/16_mahony_tilt/code.patch`.
- **Driver stage:** `it17_a`, 601 iterations, picked `model_600`
- **Run folder:** `2026-11-30_15-11-15_SM_a_it17_a`
- **Checkpoint:** `model_600.pt`, sha256 `9eb47776c98da6ae782dc5393d5245d110f5246fea8d1da09ec67e69c7c4e858`
- **Params:** `params/overrides.yaml` (`python gallop_chain/restore_params.py 16` writes the full files here). Its `deploy.yaml` and `env.yaml` name the training-time observation functions
  (`imu_robust.mahony_projected_gravity`, `imu_robust.imu_ang_vel`); the observation layout and scales are stage 12's.
  On the robot the attitude filter runs outside the policy, so the gallop is exported with stage 13's params.
- **Exact knobs:**

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/SP_b_600.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=1.6 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1 XT10_YAW_RATE=1.0 XTW_directional_progress=2.0 XTW_track_lin_vel_x=1.5 LEGS_X_CEIL=7.5 XTI_MAHONY_KP=0.5 XTI_GBIAS=0.01
```
