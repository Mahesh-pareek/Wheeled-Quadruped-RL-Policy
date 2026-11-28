# 06_sprint_tilt_calf_limits (run name: it16_c)

Sprint stage (it16) with a 20 deg tilt penalty and stronger calf limits (calf_speed -2, motor_sat -0.3, motor_excess -2). Speed cap starts at 5.0. Stalled at cmd >= 6.5.

- **Parent:** 05_hard_conditions_motor_limits/model_600.pt
- **Code:** chain commit `c742481` = this branch's code + `code.patch` (apply with `git apply gallop_chain/stages/06_sprint_tilt_calf_limits/code.patch` from the repo root, reverse it afterwards)
- **Driver stage:** `it16_c`, 1501 iterations, picked `model_1500`
- **Run folder:** `2026-11-18_14-34-10_gallopchain_it16_c`
- **Checkpoint:** `model_1500.pt` (not stored), sha256 `31ac2fbb88d5bc6de3d696cdce4609d6c15c9a35eb504cda7a9e14fcd8da9296`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT10_X_MAX=6.5 XT16_SPRINT=0.3 XT16_SPRINT_BAND=1.0 XT16_EPISODE_S=20 XT16_W_SPIN=-0.1 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/chain/gallopchain/it11_b.pt XT16_ANCHOR_W=1.0 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XT_SPEED_X_START=5.0
```
