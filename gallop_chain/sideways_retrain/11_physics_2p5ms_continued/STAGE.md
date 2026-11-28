# 11_physics_2p5ms_continued (run name: sg2_skdt25b)

Continuation. Same stage as `gallop_chain/stages/11_physics_2p5ms_continued/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../10_physics_2p5ms/model_1200.pt
- **Code:** the code of `gallop_chain/stages/11_physics_2p5ms_continued/` (this branch's code), then `gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it17_a`, 2401 iterations, picked `model_2400`
- **Run folder:** `2026-11-28_10-54-24_skdt25b_it17_a`
- **Checkpoint:** `model_2400.pt`, sha256 `331deea152529f8d535d73799d9e415c6f956030713ca9a7914fd4c6bfce0d14`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1
```

- **Exact knobs:** the line in `gallop_chain/stages/11_physics_2p5ms_continued/STAGE.md`, unchanged (as printed by `scripts/chain/chain_stage.sh`).
