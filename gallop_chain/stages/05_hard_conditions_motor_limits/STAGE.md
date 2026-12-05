# 05_hard_conditions_motor_limits (run name: sg2_it11b)

Hard conditions start here (weak motors 0.85, low grip 0.25, side-collision terms, heavy corner payloads, 1.5 cm self-clearance). Motor-limit penalties: torque beyond 0.95 x DC curve, 0.1 rad hard-stop barrier, joint speed shoulder. Trained with sideways tracking (the `XTY_*` knobs below, `gallop_chain/sideways_retrain/README.md`).

- **Parent:** 04_wheels_freed_heading_features/model_500.pt
- **Code:** this repository's code + `code.patch` (apply with `git apply gallop_chain/stages/05_hard_conditions_motor_limits/code.patch` from the repo root, reverse it afterwards). Then `gallop_chain/sideways_retrain/side_track.py` copied into `initial_iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (a two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it11_b`, 601 iterations, picked `model_600`
- **Run folder:** `2026-11-28_03-49-49_gallopchain_it11_b`
- **Checkpoint:** `model_600.pt`, sha256 `eaa4b5503b7a83ce639385856e69458d5a66591563195bdc34ca9853d64427a1`
- **Params:** `params/overrides.yaml` (the run's own agent/env/deploy yaml, stored as differences; `python gallop_chain/restore_params.py 05` writes the full files here)
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTM=1
```

- **Sideways knobs** (environment, read by `initial_iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
```

- **Without sideways tracking:** the same stage was first trained without the `XTY_*` knobs as part of speed bands v2's gallop chain (run name `it11_b`, run folder `2026-11-18_13-30-45_gallopchain_it11_b`, checkpoint `model_600.pt`, sha256 `289f4b09354ef9e036bf8eb51f201b74bc2b1aa84c9d4135a5f8ed42c1404212`, not stored). Its `env.yaml` differed only in the sideways terms: tracking weights 0.3 instead of 1.5, `joint_deviation_hip` -0.1 instead of -1.0.
