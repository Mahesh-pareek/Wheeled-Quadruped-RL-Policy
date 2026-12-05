# 13_pushes_1p6_exported_gallop (run name: sg2_skp16)

Stronger random pushes: velocity kicks up to 1.6 m/s instead of 1.1 m/s (`XT_PUSH_XY=1.6`), nothing else changed. Trained with sideways tracking (the `XTY_*` knobs below, `gallop_chain/sideways_retrain/README.md`).

- **Parent:** 12_commands_up_to_8p5/model_2400.pt
- **Code:** this repository's code + `code.patch` (apply with `git apply gallop_chain/stages/13_pushes_1p6_exported_gallop/code.patch` from the repo root, reverse it afterwards). The patch only adds knobs that are off unless set (`XTI_*` IMU knobs), so with this stage's settings the trained task matches stages 10-12 except for the push strength. Then `gallop_chain/sideways_retrain/side_track.py` copied into `initial_iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (a two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it17_a`, 2401 iterations, picked `model_2400`
- **Run folder:** `2026-11-28_15-21-18_skp16_it17_a`
- **Checkpoint:** `model_2400.pt` (speed bands v3-v4's `submission/final_weights.pt`; v5's is stage 18's `model_200.pt`), sha256 `fd636ec7d34f73bce0a758d7f0bb3c7c55eda0e297a450181aaa0f1c8d264602`
- **Params:** `params/overrides.yaml` (the run's own settings as differences from earlier stages; `python gallop_chain/restore_params.py 13` writes the full agent/env/deploy yaml here)
- **Export** (speed bands v3-v4's `final_policy/nets/gallop.pt`): `initial_iterations/it10_heading/make_submission.py gallop_chain/stages/13_pushes_1p6_exported_gallop/model_2400.pt gallop_chain/stages/13_pushes_1p6_exported_gallop/params sideways_gallop --sym 0 --vx 8.5`, (writes `submissions/final/sideways_gallop/`), then `python final_policy/hip_clamp.py submissions/final/sideways_gallop <out dir> 25` (hip side-joint targets held to +-25 deg). Speed bands v5 ships stage 18 instead; `multi_net_policy_training/tilt_estimator/data_policies.sh` still exports this stage for the estimator's version 4 data policies.
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins; `XT16_ANCHOR_W=0` makes the anchor checkpoint unused):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/skcap85_2400.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=1.6
```

- **Sideways knobs** (environment, read by `initial_iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1
```

- **Without sideways tracking:** the same stage was first trained without the `XTY_*` knobs as part of speed bands v2's gallop chain (run name `push16`, run folder `2026-11-19_12-36-01_skp16_it17_a`, checkpoint `model_2400.pt`, sha256 `343028249e367d8b2bbf97d55caac1e725ddbc6d01e9ee4df36a19472c2fe21b`, not stored). Its `env.yaml` differed only in the sideways terms: tracking weights 0.3 instead of 1.5, `joint_deviation_hip` -0.1 instead of -1.0, and the stock (not command-scaled) sideways functions.
