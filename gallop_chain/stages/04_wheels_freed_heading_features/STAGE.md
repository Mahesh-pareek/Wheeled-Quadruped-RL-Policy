# 04_wheels_freed_heading_features (run name: sg2_sfw)

First chain stage: heading-feature network (it10), wheels freed. Gallop terms (pair_similarity 0.5, gallop_gap 2.0) and the v6w5 yaw terms are on in every chain stage. Trained with sideways tracking (the `XTY_*` knobs below, `gallop_chain/sideways_retrain/README.md`).

- **Parent:** 03_yaw_tracking/model_5500.pt
- **Code:** this repository's code + `code.patch` (apply with `git apply gallop_chain/stages/04_wheels_freed_heading_features/code.patch` from the repo root, reverse it afterwards). Then `gallop_chain/sideways_retrain/side_track.py` copied into `initial_iterations/` and `gallop_chain/sideways_retrain/side_track_04.patch` applied (a two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it10_sfw`, 501 iterations, picked `model_500`
- **Run folder:** `2026-11-28_03-27-44_gallopchain_it10_sfw`
- **Checkpoint:** `model_500.pt`, sha256 `4ecf360bb410e21814b1115f95959e15219a20e668fe3b72179a23bdfccbbc47`
- **Params:** `params/overrides.yaml` (the run's own agent/env/deploy yaml, stored as differences; `python gallop_chain/restore_params.py 04` writes the full files here)
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-1.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001
```

- **Sideways knobs** (environment, read by `initial_iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
```

- **Without sideways tracking:** the same stage was first trained without the `XTY_*` knobs as part of speed bands v2's gallop chain (run name `it10_sfw`, run folder `2026-11-18_00-35-57_gallopchain_it10_sfw`, checkpoint `model_500.pt`, sha256 `8818f407d0d572fbebca988d48eac2b4d13c6495ffe9fc540504d99664810392`, not stored). Its `env.yaml` differed only in the sideways terms: tracking weights 0.3 instead of 1.5, `joint_deviation_hip` -0.1 instead of -1.0.
