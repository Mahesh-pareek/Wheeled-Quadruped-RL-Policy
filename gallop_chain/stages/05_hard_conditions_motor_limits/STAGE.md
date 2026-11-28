# 05_hard_conditions_motor_limits (run name: it11_b)

Hard conditions start here (weak motors 0.85, low grip 0.25, side-collision terms, heavy corner payloads, 1.5 cm self-clearance). Motor-limit penalties: torque beyond 0.95 x DC curve, 0.1 rad hard-stop barrier, joint speed shoulder.

- **Parent:** 04_wheels_freed_heading_features/model_500.pt (heading gain seeded, gI 6)
- **Code:** chain commit `7ed46f8` = this branch's code + `code.patch` (apply with `git apply gallop_chain/stages/05_hard_conditions_motor_limits/code.patch` from the repo root, reverse it afterwards)
- **Driver stage:** `it11_b`, 601 iterations, picked `model_600`
- **Run folder:** `2026-11-18_13-30-45_gallopchain_it11_b`
- **Checkpoint:** `model_600.pt` (not stored), sha256 `289f4b09354ef9e036bf8eb51f201b74bc2b1aa84c9d4135a5f8ed42c1404212`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTM=1
```
