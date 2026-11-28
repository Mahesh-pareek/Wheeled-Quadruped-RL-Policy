# 13_pushes_1p6_exported_gallop (run name: sg2_skp16)

Random pushes 1.1 -> 1.6 m/s. Exported as `policy/nets/gallop.pt`. Same stage as `gallop_chain/stages/13_pushes_1p6/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../12_commands_up_to_8p5/model_2400.pt
- **Code:** the code of `gallop_chain/stages/13_pushes_1p6/` (this branch's code + that folder's `code.patch`), then `gallop_chain/sideways_retrain/side_track.patch` on top (adds `iterations/side_track.py` and its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it17_a`, 2401 iterations, picked `model_2400`
- **Run folder:** `2026-11-28_15-21-18_skp16_it17_a`
- **Checkpoint:** stored as `submission/final_weights.pt` (not repeated here), sha256 `fd636ec7d34f73bce0a758d7f0bb3c7c55eda0e297a450181aaa0f1c8d264602`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Export:** `iterations/it10_heading/make_submission.py submission/final_weights.pt gallop_chain/sideways_retrain/13_pushes_1p6_exported_gallop/params sideways_gallop --sym 0 --vx 8.5`, (writes `submissions/final/sideways_gallop/`), then `python policy/hip_clamp.py submissions/final/sideways_gallop <out dir> 25` (hip side-joint targets held to +-25 deg); the result equals `policy/nets/gallop.pt` (checked: max action difference 0).

- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1
```

- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/skcap85_2400.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=1.6
```
