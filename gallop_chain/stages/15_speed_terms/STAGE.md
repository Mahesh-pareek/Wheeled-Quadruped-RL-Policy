# 15_speed_terms (run name: SP_b)

Stage 14 holds its heading but tops out near 6 m/s at commands 6-7 (stage 13: 6.9 m/s). This stage raises the progress
and forward-tracking weights (`XTW_directional_progress=2.0`, `XTW_track_lin_vel_x=1.5`) and the forward command cap
from 7.0 to 7.5 m/s (`LEGS_X_CEIL=7.5`). Commands 5-7 then give 6.00/6.98/6.96 m/s (friction 0.2: 6.13/7.06/7.04) with
the heading within 8° except at cmd 3.

- **Parent:** 14_euler_yaw_rate_heading/model_1200.pt
- **Code:** this repository's code + `code.patch` (stage 14's changes plus `initial_iterations/reward_weights.py`, the `XTW_<term>=<weight>` overrides applied after every term hook). Apply from the repo root with `git apply gallop_chain/stages/15_speed_terms/code.patch` instead of stage 14's patch.
- **Driver stage:** `it17_a`, 601 iterations, picked `model_600`
- **Run folder:** `2026-11-30_04-49-05_SP_b_it17_a`
- **Checkpoint:** `model_600.pt`, sha256 `e765839274afb93685235804f1fcb6acc51b936aa9dc5a92fde7df10e884e32f`
- **Params:** `params/overrides.yaml` (the run's own agent/env/deploy yaml, stored as differences; `python gallop_chain/restore_params.py 15` writes the full files here)
- **Exact knobs:**

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/GE_a_1200.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=1.6 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1 XT10_YAW_RATE=1.0 XTW_directional_progress=2.0 XTW_track_lin_vel_x=1.5 LEGS_X_CEIL=7.5
```
