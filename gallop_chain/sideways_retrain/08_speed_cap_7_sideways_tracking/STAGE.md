# 08_speed_cap_7_sideways_tracking (run name: sg2_sk17)

Fast cap to 7, lateral-velocity term, heading -4. Same stage as `gallop_chain/stages/08_speed_cap_7_sideways_tracking/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../07_stiff_knee/model_799.pt
- **Code:** the code of `gallop_chain/stages/08_speed_cap_7_sideways_tracking/` (this branch's code + that folder's `code.patch`), then `gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it17_a`, 2401 iterations, picked `model_2400`
- **Run folder:** `2026-11-28_06-12-58_stiffknee17_it17_a`
- **Checkpoint:** `model_2400.pt`, sha256 `45106491187fa2014f64d4bf3cb950610827c4b0acb0e6d4da6b2e0e12529e47`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
```

- **Exact knobs:** the line in `gallop_chain/stages/08_speed_cap_7_sideways_tracking/STAGE.md`, unchanged (as printed by `scripts/chain/chain_stage.sh`).
