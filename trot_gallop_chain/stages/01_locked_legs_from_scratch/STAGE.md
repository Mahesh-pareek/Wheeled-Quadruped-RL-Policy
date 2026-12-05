# 01: locked legs from scratch

- **Start:** random initialisation; normal PPO (lr 1e-3, adaptive, initial std 1.0). 3000 iterations, 4096 environments.
- **Recipe:** `gate_stage.sh locked`, i.e. the Stride control profile with the wheels locked. Wheel armature 20, used in training only; the wheel velocity target is held at 0.
- **Legs-only stage-1 rules:** no wheel_contact_cycles / wheel_air_dwell penalty; feet_air_time +0.5 (threshold 0.1 s).
- **Knobs:**
  ```
  STRIDE_WHEEL_ARMATURE=20 STRIDE_ACS=1 STRIDE_HEADING_TAU=20 GATE_W_GAP=-1.0 GATE_W_HIP=-0.5 GATE_W_HIPACC=-5e-6
  GATE_W_HIPVEL=-0.025 GATE_W_HEADING=-3.0 GATE_W_VY=4.0 STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0
  ```
  - `STRIDE_BENCH_MOTOR=1`: the measured leg-actuator curve |tau| <= s * min(38.71, 53.34 - 0.9759 kw - 0.04997 (kw)^2), with s = k = 1 on hip/thigh and 2 on the knee, and mirrored braking.
  - `STRIDE_W_TRQ90`: penalty above 90 % of that curve.
- **Checkpoints:**
  - `model_650` is an early locked-stage checkpoint.
  - `model_2999` is the final one (sha256 `b05360bb124a…`). It is the warm start of stage 02.
- **Code:** `../../code/`, with this stage's own versions of the files it changed in `changed_code/` (the training package at the commit that trained this stage).
- **Result:** trot with locked wheels, 4.1 m/s (4.75 m/s on the bench curve), cost of transport 0.62-0.67.
