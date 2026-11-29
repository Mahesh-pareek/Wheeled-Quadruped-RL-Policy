# 03_attitude_filter_exported_stride_sprint (run name: IS_b_warm)

400 more sprint iterations in which most of the worlds see the tilt the way an IMU attitude filter reports it, not the
true tilt. A deployed robot estimates its tilt from the IMU; under sustained acceleration that estimate leans (the
realistic preset of the final-eval/version-1 branch uses a Mahony filter, kp 0.5, ~2 s, and is off by 11.7° on average
and 22° at most on its flat 8.5 m/s dash), and stage 02's net, trained on the true tilt, slows to 4-5 m/s there.

- **Parent:** 02_sprint_longer_calf_free_exported_stride_sprint/model_1999.pt (sha256 `33bbee6b…`)
- **Code:** `outer_policy_training/stride_v3/` + `outer_policy_training/gallop_sprint/code.patch` + `outer_policy_training/gallop_sprint/attitude.patch` (README, "Code")
- **What the attitude knobs do:** `STRIDE_IMU_TAU=1.0:3.0` replaces the actor's projected gravity with a filtered estimate: a world-frame gravity vector pulled towards the accelerometer's specific-force direction with a time constant drawn per episode from 1-3 s, so it leans under acceleration. `STRIDE_IMU_EXACT=0.1`: 10 % of episodes keep the true tilt. `STRIDE_GYRO_BIAS=0.02`: a fixed per-episode gyro bias of up to ±0.02 rad/s per axis. The filter follows the one on the stride-hwfaith/version-1 branch.
- **Driver:** `bash gate_stage.sh warm 400 1024 cuda:0` (`SG_REC=sprint`), picked `model_399`
- **Run folder:** `2026-11-29_20-43-28_IS_b_warm`
- **Checkpoint:** `model_399.pt`, sha256 `164a8942fc838018a198733f58583fd91aca88ff86f00393428c597cc4c76e04`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Export:** `python scripts/stride_control/export.py --symmetry 0.5 --tau-i 4` (from `outer_policy_training/stride_v3/`) `model_399.pt params <dir>`, then `python policy/hip_clamp.py <dir> <out dir> 25`; the result equals `policy/nets/stride_sprint.pt` (checked: max action difference 0). The attitude filter is a training-time model only: the exported net reads the deploy observation's projected gravity as before.
- **Exact knobs** (as printed by `gate_stage.sh`, last value wins):

```
STRIDE_CLEARANCE_WEIGHT=200 STRIDE_DECIMATION=8 STRIDE_DEFAULT_POSE=1 STRIDE_ENTROPY=0.0005 STRIDE_FAST_BAND=0.5 STRIDE_HEADING_TAU=20 STRIDE_IMPRATIO=100 STRIDE_LEG_STD=0.15 STRIDE_LR=0.00008 STRIDE_NOMINAL_FRACTION=1.0 STRIDE_PAYLOAD=rigid STRIDE_PROGRESS=10.0 STRIDE_SIM_DT=0.0025 STRIDE_STRAIGHT_LANES=18 STRIDE_SURFACES=none STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=0 STRIDE_WHEEL_STD=0.15 STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_SAVE_INTERVAL=25 STRIDE_IMU_TAU=1.0:3.0 STRIDE_BENCH_MOTOR=mix:0.5 STRIDE_SPEED_CAP=9.5 STRIDE_FREE_CALF=1 STRIDE_IMU_EXACT=0.1 STRIDE_GYRO_BIAS=0.02 GATE_HIPBAND_DEG=20 GATE_W_HIPBAND=-1.0 GATE_W_HFLOOR=-2.0 STRIDE_PROFILE=fast
```
