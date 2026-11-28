# 05_hard_conditions_motor_limits (run name: sg2_it11b)

Hard conditions and motor-limit penalties. Same stage as `gallop_chain/stages/05_hard_conditions_motor_limits/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../04_wheels_freed_heading_features/model_500.pt
- **Code:** the code of `gallop_chain/stages/05_hard_conditions_motor_limits/` (this branch's code + that folder's `code.patch`), then `gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it11_b`, 601 iterations, picked `model_600`
- **Run folder:** `2026-11-28_03-49-49_gallopchain_it11_b`
- **Checkpoint:** `model_600.pt`, sha256 `eaa4b5503b7a83ce639385856e69458d5a66591563195bdc34ca9853d64427a1`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
```

- **Exact knobs:** the line in `gallop_chain/stages/05_hard_conditions_motor_limits/STAGE.md`, unchanged (as printed by `scripts/chain/chain_stage.sh`).
