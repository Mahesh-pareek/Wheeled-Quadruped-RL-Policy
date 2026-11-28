# 06_sprint_tilt_calf_limits (run name: sg2_it16c)

Sprint stage, 20 deg tilt penalty, stronger calf limits. Same stage as `gallop_chain/stages/06_sprint_tilt_calf_limits/` with sideways tracking added; every printed setting matches that stage apart from the anchor checkpoint path (unused for the result: it is the parent checkpoint under another name).

- **Parent:** ../05_hard_conditions_motor_limits/model_600.pt
- **Code:** the code of `gallop_chain/stages/06_sprint_tilt_calf_limits/` (this branch's code + that folder's `code.patch`), then `gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it16_c`, 1501 iterations, picked `model_1500`
- **Run folder:** `2026-11-28_04-19-58_gallopchain_it16_c`
- **Checkpoint:** `model_1500.pt`, sha256 `3a454506d78718258168c0eb606ac29bff8247d7fe33a70f6743a3a74a7834b6`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
```

- **Exact knobs:** the line in `gallop_chain/stages/06_sprint_tilt_calf_limits/STAGE.md`, unchanged apart from `XT16_ANCHOR_CKPT=logs/warm/gcL_it11_b.pt` (as printed by `scripts/chain/chain_stage.sh`).
