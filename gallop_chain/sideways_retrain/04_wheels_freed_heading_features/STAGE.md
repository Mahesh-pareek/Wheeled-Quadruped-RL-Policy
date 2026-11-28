# 04_wheels_freed_heading_features (run name: sg2_sfw)

Wheels freed, heading features, gallop and yaw terms on. Same stage as `gallop_chain/stages/04_wheels_freed_heading_features/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../../stages/03_yaw_tracking/model_5500.pt
- **Code:** the code of `gallop_chain/stages/04_wheels_freed_heading_features/` (this branch's code + that folder's `code.patch`), then `gallop_chain/sideways_retrain/side_track_04.patch` on top (adds `iterations/side_track.py` and its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it10_sfw`, 501 iterations, picked `model_500`
- **Run folder:** `2026-11-28_03-27-44_gallopchain_it10_sfw`
- **Checkpoint:** `model_500.pt`, sha256 `4ecf360bb410e21814b1115f95959e15219a20e668fe3b72179a23bdfccbbc47`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
```

- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-1.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001
```
