# 05_hard_conditions_motor_limits (run name: sg2_it11b)

Hard conditions and motor-limit penalties. Same stage as `gallop_chain/stages/05_hard_conditions_motor_limits/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../04_wheels_freed_heading_features/model_500.pt
- **Code:** the code of `gallop_chain/stages/05_hard_conditions_motor_limits/` (this branch's code + that folder's `code.patch`), then `gallop_chain/sideways_retrain/side_track.patch` on top (adds `iterations/side_track.py` and its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it11_b`, 601 iterations, picked `model_600`
- **Run folder:** `2026-11-28_03-49-49_gallopchain_it11_b`
- **Checkpoint:** `model_600.pt`, sha256 `eaa4b5503b7a83ce639385856e69458d5a66591563195bdc34ca9853d64427a1`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
```

- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTM=1
```
