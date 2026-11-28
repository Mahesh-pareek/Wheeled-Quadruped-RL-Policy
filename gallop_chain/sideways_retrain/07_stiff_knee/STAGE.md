# 07_stiff_knee (run name: sg2_stiffknee)

Knee band and swing share. Same stage as `gallop_chain/stages/07_stiff_knee/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../06_sprint_tilt_calf_limits/model_1500.pt
- **Code:** the code of `gallop_chain/stages/07_stiff_knee/` (this branch's code + that folder's `code.patch`), then `gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it16_c`, 800 iterations, picked `model_799`
- **Run folder:** `2026-11-28_05-34-18_stiffknee_it16_c`
- **Checkpoint:** `model_799.pt`, sha256 `ac628d7198289e424b86f66cf563192272e2dbf5148e59c8d78a57bbb990e56b`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
```

- **Exact knobs:** the line in `gallop_chain/stages/07_stiff_knee/STAGE.md`, unchanged (as printed by `scripts/chain/chain_stage.sh`).
