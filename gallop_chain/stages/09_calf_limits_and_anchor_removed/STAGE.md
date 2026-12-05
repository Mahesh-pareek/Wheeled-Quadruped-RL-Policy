# 09_calf_limits_and_anchor_removed (run name: sg2_skspeed)

Speed run: knee_band, calf_speed, motor_sat count and the parent anchor removed; cap 7 from the start. 5.1-5.5 m/s; wheels now speed-limited. Trained with sideways tracking (the `XTY_*` knobs below, `gallop_chain/sideways_retrain/README.md`).

- **Parent:** 08_speed_cap_7_sideways_tracking/model_2400.pt
- **Code:** this repository's code + stage 08's `code.patch` (the same code; apply with `git apply gallop_chain/stages/08_speed_cap_7_sideways_tracking/code.patch` from the repo root, reverse it afterwards). Then `gallop_chain/sideways_retrain/side_track.py` copied into `initial_iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (a two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it17_a`, 2401 iterations, picked `model_2400`
- **Run folder:** `2026-11-28_08-01-09_skspeed_it17_a`
- **Checkpoint:** `model_2400.pt`, sha256 `15adafbb5c9119e721dcabc29431ec5d7c7b9837ed30bbc146b150dcb073a66b`
- **Params:** `params/overrides.yaml` (the run's own agent/env/deploy yaml, stored as differences; `python gallop_chain/restore_params.py 09` writes the full files here)
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/sk17_2400.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT_SPEED_X_START=7.0 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0
```

- **Sideways knobs** (environment, read by `initial_iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1
```

- **Without sideways tracking:** the same stage was first trained without the `XTY_*` knobs as part of speed bands v2's gallop chain (run name `speed`, run folder `2026-11-18_22-01-14_skspeed_it17_a`, checkpoint `model_2400.pt`, sha256 `9b3f4425983e37d5783e7e4b094584047d48868d2473fed233308a32aafb9be7`, not stored). Its `env.yaml` differed only in the sideways terms: tracking weights 0.3 instead of 1.5, `joint_deviation_hip` -0.1 instead of -1.0, and the stock (not command-scaled) sideways functions.
