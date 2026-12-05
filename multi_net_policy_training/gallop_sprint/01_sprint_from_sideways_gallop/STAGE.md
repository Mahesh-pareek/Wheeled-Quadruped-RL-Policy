# 01_sprint_from_sideways_gallop (run name: AT_sprint_skp16_s1)

Stride v3's sprint recipe (fast profile, 2.5 ms physics, decimation 8, speed cap 9.5, 1024 envs, teacher anchor 0.02) started from the sideways gallop instead of Stride's own control actor. Half the worlds use the measured leg-actuator curve.

- **Parent:** a gain-12 export of `gallop_chain/stages/13_pushes_1p6_exported_gallop/model_2400.pt` (sideways gallop stage 13) (`python scripts/stride_control/export.py --gain 12 --tau-i 4 --symmetry 0`, the warm-start procedure Stride v3 used for its own actors)
- **Code:** `multi_net_policy_training/stride_v3/` + `multi_net_policy_training/gallop_sprint/code.patch` (apply from the repo root with `git apply --directory=multi_net_policy_training/stride_v3 multi_net_policy_training/gallop_sprint/code.patch`; it adds the measured-motor mix, gate terms, self-clearance, shove/gallop modules, the calf switch and `gate_stage.sh`)
- **Driver:** `bash gate_stage.sh warm 600 1024 cuda:0` with the knobs below, picked `model_599`
- **Run folder:** `2026-11-28_19-17-56_AT_sprint_skp16_s1_warm`
- **Checkpoint:** `model_599.pt`, sha256 `3aaa1946fb1a8167a63b222ede2a40a07a56bdf6cee43750627ca8869c93280c`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Exact knobs** (as printed by `gate_stage.sh`, last value wins):

```
STRIDE_CLEARANCE_WEIGHT=200 STRIDE_DECIMATION=8 STRIDE_DEFAULT_POSE=1 STRIDE_ENTROPY=0.0005 STRIDE_FAST_BAND=0.5 STRIDE_HEADING_TAU=20 STRIDE_IMPRATIO=100 STRIDE_LEG_STD=0.15 STRIDE_LR=0.00008 STRIDE_NOMINAL_FRACTION=1.0 STRIDE_PAYLOAD=rigid STRIDE_PROGRESS=10.0 STRIDE_SIM_DT=0.0025 STRIDE_STRAIGHT_LANES=18 STRIDE_SURFACES=none STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=0 STRIDE_WHEEL_STD=0.15 STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_SAVE_INTERVAL=25 STRIDE_BENCH_MOTOR=mix:0.5 STRIDE_SPEED_CAP=9.5 GATE_HIPBAND_DEG=20 GATE_W_HIPBAND=-1.0 GATE_W_HFLOOR=-2.0 STRIDE_PROFILE=fast GATE_VY_SCALE=1.0:7.0:0.1
```
