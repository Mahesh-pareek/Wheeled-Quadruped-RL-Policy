# gallop_robust stage (run name: RB_gal_warm)

Stride v3's robust recipe for 600 iterations, warm-started from the sideways gallop (actor and critic transferred;
optimizer, iteration counter and curriculum fresh).

- **Parent:** the gain-12 export of the sideways gallop (README, "Warm start")
- **Code:** `multi_net_policy_training/stride_v3/` + `multi_net_policy_training/gallop_sprint/code.patch` + `multi_net_policy_training/gallop_robust/code.patch`
- **Driver:** `bash gate_stage.sh warm 600 1024 cuda:0` (`SG_REC=robust`), picked `model_599`
- **Run folder:** `2026-11-29_13-08-40_RB_gal_warm`
- **Checkpoint:** `model_599.pt`, sha256 `b10d6356e138f28337c35317fd4cedc487b3d2d2e59b95baf59e676059eeff1c`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Export:** `python scripts/stride_control/export.py --symmetry 0 --tau-i 20 --yaw-rate-blend 1.0` (from `multi_net_policy_training/stride_v3/`) `model_599.pt params <dir>`, then `python final_policy/hip_clamp.py <dir> <out dir> 25`; the result equals the robust net of the builds before the wheel-speed cap, `stride_robust.pt` (checked: max action difference 0). The heading filter's settings are the ones the run trained with (`params/env.yaml`, `heading_feat`: `tau_i: 20.0`, `yaw_rate_blend: 1.0`, i.e. the Euler yaw rate from the gyro and the projected gravity). Version 4 exported it with `--tau-i 4` and no blend (the export defaults), so the network's heading input integrated the body-z gyro instead, which misses the turn the gait's coupled pitch and roll cause. No gain flag: the warm start already carries gain 12.
- **Exact knobs** (as printed by `gate_stage.sh`, last value wins):

```
STRIDE_DECIMATION=8 STRIDE_HEADING_TAU=20 STRIDE_LR=0.0001 STRIDE_NOMINAL_FRACTION=0.65 STRIDE_PROGRESS=3.0 STRIDE_SIM_DT=0.0025 STRIDE_SURFACES=mixed STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=8 STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_SAVE_INTERVAL=25 STRIDE_BENCH_MOTOR=mix:0.5 STRIDE_SPEED_CAP=8.5 GATE_HIPBAND_DEG=20 GATE_HEADING_VMIN=6 GATE_W_HIPBAND=-1.0 GATE_W_HEADING_HI=-40 GATE_W_HFLOOR=-2.0 STRIDE_PROFILE=fast GATE_VY_SCALE=1.0:7.0:0.1
```
