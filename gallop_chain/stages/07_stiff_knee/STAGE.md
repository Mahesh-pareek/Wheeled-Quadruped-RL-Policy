# 07_stiff_knee (run name: stiffknee)

Stiff-knee fine-tune in the it16 env, 800 iterations: knee_band -1 outside +-0.25 rad of the default calf angle, swing_share +2. Removed the stall; calf range -30 %.

- **Parent:** 06_sprint_tilt_calf_limits/model_1500.pt
- **Code:** chain commit `52a1e00` = this branch's code + `code.patch` (apply with `git apply gallop_chain/stages/07_stiff_knee/code.patch` from the repo root, reverse it afterwards)
- **Driver stage:** `it16_c`, 800 iterations, picked `model_799`
- **Run folder:** `2026-11-18_16-01-31_stiffknee_it16_c`
- **Checkpoint:** `model_799.pt` (not stored), sha256 `87ba82a005aa8d87ff4e27b769c8f1c01f740c0dad342a608159064f679ff9bb`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT10_X_MAX=6.5 XT16_SPRINT=0.3 XT16_SPRINT_BAND=1.0 XT16_EPISODE_S=20 XT16_W_SPIN=-0.1 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/gcL_it16_c.pt XT16_ANCHOR_W=1.0 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XT_SPEED_X_START=5.0 XT16_ANCHOR_W=0.2 XT16_ANCHOR_ITERS=300
```
