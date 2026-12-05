# 02_sprint_longer_calf_free_exported_stride_sprint (run name: AT_sprint2_skp16_s2)

2000 more sprint iterations with the calf taken out of the torque, joint-limit and joint-speed penalties (`STRIDE_FREE_CALF=1`).

- **Parent:** 01_sprint_from_sideways_gallop/model_599.pt
- **Code:** `multi_net_policy_training/stride_v3/` + `multi_net_policy_training/gallop_sprint/code.patch` (apply from the repo root with `git apply --directory=multi_net_policy_training/stride_v3 multi_net_policy_training/gallop_sprint/code.patch`; it adds the measured-motor mix, gate terms, self-clearance, shove/gallop modules, the calf switch and `gate_stage.sh`)
- **Driver:** `bash gate_stage.sh warm 2000 1024 cuda:0`, picked `model_1999`
- **Run folder:** `2026-11-28_19-42-22_AT_sprint2_skp16_s2_warm`
- **Checkpoint:** `model_1999.pt`, sha256 `33bbee6becb618191f385632a1575da03935dfc926fd4814584dbe42858c1c59`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Export:** `python scripts/stride_control/export.py --symmetry 0.5 --tau-i 20 --yaw-rate-blend 1.0` (from `multi_net_policy_training/stride_v3/`) `model_1999.pt params <dir>`, then `python final_policy/hip_clamp.py <dir> <out dir> 25`; the result equals `final_policy/nets/stride_sprint.pt` (checked: max action difference 0). The heading filter's settings are the ones the run trained with (`params/env.yaml`, `heading_feat`: `tau_i: 20.0`, `yaw_rate_blend: 1.0`, i.e. the Euler yaw rate from the gyro and the projected gravity). Version 4 exported it with `--tau-i 4` and no blend (the export defaults), so the network's heading input integrated the body-z gyro instead, which misses the turn the gait's coupled pitch and roll cause.
- **Exact knobs** (as printed by `gate_stage.sh`, last value wins):

```
STRIDE_CLEARANCE_WEIGHT=200 STRIDE_DECIMATION=8 STRIDE_DEFAULT_POSE=1 STRIDE_ENTROPY=0.0005 STRIDE_FAST_BAND=0.5 STRIDE_HEADING_TAU=20 STRIDE_IMPRATIO=100 STRIDE_LEG_STD=0.15 STRIDE_LR=0.00008 STRIDE_NOMINAL_FRACTION=1.0 STRIDE_PAYLOAD=rigid STRIDE_PROGRESS=10.0 STRIDE_SIM_DT=0.0025 STRIDE_STRAIGHT_LANES=18 STRIDE_SURFACES=none STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=0 STRIDE_WHEEL_STD=0.15 STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_SAVE_INTERVAL=25 STRIDE_BENCH_MOTOR=mix:0.5 STRIDE_SPEED_CAP=9.5 STRIDE_FREE_CALF=1 GATE_HIPBAND_DEG=20 GATE_W_HIPBAND=-1.0 GATE_W_HFLOOR=-2.0 STRIDE_PROFILE=fast GATE_VY_SCALE=1.0:7.0:0.1
```
