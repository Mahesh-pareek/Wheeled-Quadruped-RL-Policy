# 14_euler_yaw_rate_heading (run name: GE_a)

The gallop's heading feature integrated the body-z gyro rate. The gallop rocks in pitch and roll together, which turns
the robot while the body-z rate averages near zero, so the feature never saw that turn (4 m/s: -19° in 15 s), while the
heading reward (`heading_hold_long`) charged the true heading. This stage feeds the feature the Euler yaw rate instead
(`XT10_YAW_RATE=1.0`: (sin(roll) w_y + cos(roll) w_z) / cos(pitch), from the projected gravity, the formula Stride's nets
use). Nothing else changed. Heading after 15 s at 4/5/6/7 m/s (perfect sensors, simulator motors): -6.0/+0.4/+5.4/+1.0°
(stage 13: -19.9/-8.9/-13.0/-10.3°).

- **Parent:** 13_pushes_1p6_exported_gallop/model_2400.pt
- **Code:** chain commit `3aba559` = this branch's code + `code.patch` (apply with `git apply gallop_chain/stages/14_euler_yaw_rate_heading/code.patch` from the repo root, reverse it afterwards): the `XT10_YAW_RATE` blend in `iterations/it10_heading/features.py`, and the `XTI_*` IMU knobs of stage 13 (off unless set). Sideways tracking as stage 13 (`gallop_chain/sideways_retrain/`).
- **Driver stage:** `it17_a`, 1201 iterations, picked `model_1200`
- **Run folder:** `2026-11-30_03-11-34_GE_a_it17_a`
- **Checkpoint:** `model_1200.pt`, sha256 `030ceaf023569792a748030ad4d7a5a9884237c796a619569b04fafc37ac645e`
- **Params:** `params/` (the run's own yaml; `env.yaml` equals stage 13's and `deploy.yaml` stage 12's, stored once, `bash scripts/restore_copies.sh` puts them back)
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins; the sideways knobs are included):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/sg2_skp16_2400.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=1.6 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1 XT10_YAW_RATE=1.0
```
