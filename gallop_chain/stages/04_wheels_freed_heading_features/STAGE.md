# 04_wheels_freed_heading_features (run name: it10_sfw)

First chain stage: heading-feature network (it10), wheels freed. Gallop terms (pair_similarity 0.5, gallop_gap 2.0) and the v6w5 yaw terms are on in every chain stage.

- **Parent:** 03_yaw_tracking/model_5500.pt (padded by the driver: +12 actor / +2 critic inputs, wheel outputs zeroed, `ZERO_WHEELS=1`)
- **Code:** chain commit `03370a3` = this branch's code + `code.patch` (apply with `git apply gallop_chain/stages/04_wheels_freed_heading_features/code.patch` from the repo root, reverse it afterwards)
- **Driver stage:** `it10_sfw`, 501 iterations, picked `model_500`
- **Run folder:** `2026-11-18_00-35-57_gallopchain_it10_sfw`
- **Checkpoint:** `model_500.pt` (not stored), sha256 `8818f407d0d572fbebca988d48eac2b4d13c6495ffe9fc540504d99664810392`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-1.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001
```
