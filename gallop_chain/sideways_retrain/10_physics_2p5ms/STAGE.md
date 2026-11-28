# 10_physics_2p5ms (run name: sg2_skdt25)

Same, at 2.5 ms physics / decimation 8. Same stage as `gallop_chain/stages/10_physics_2p5ms/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../09_calf_limits_and_anchor_removed/model_2400.pt
- **Code:** the code of `gallop_chain/stages/10_physics_2p5ms/` (this branch's code), then `gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it17_a`, 1201 iterations, picked `model_1200`
- **Run folder:** `2026-11-28_09-45-53_skdt25_it17_a`
- **Checkpoint:** `model_1200.pt`, sha256 `f3da087b1005ec6a8b294505609fb12280bc7ae3b85bc6cecd8093afa1e2675d`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1
```

- **Exact knobs:** the line in `gallop_chain/stages/10_physics_2p5ms/STAGE.md`, unchanged (as printed by `scripts/chain/chain_stage.sh`).
