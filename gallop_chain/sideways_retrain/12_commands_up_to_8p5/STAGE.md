# 12_commands_up_to_8p5 (run name: sg2_skcap85)

Commands up to 8.5 m/s. From here the raised sideways weight applies only with a sideways command. Same stage as `gallop_chain/stages/12_commands_up_to_8p5/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../11_physics_2p5ms_continued/model_2400.pt
- **Code:** the code of `gallop_chain/stages/12_commands_up_to_8p5/` (this branch's code), then `gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it17_a`, 2401 iterations, picked `model_2400`
- **Run folder:** `2026-11-28_13-04-26_skcap85_it17_a`
- **Checkpoint:** `model_2400.pt`, sha256 `f9125ee99a7fa95ab6a472507870f2e7d6e60895e15ecf1b596d2d5f2ca2b828`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1
```

- **Exact knobs:** the line in `gallop_chain/stages/12_commands_up_to_8p5/STAGE.md`, unchanged (as printed by `scripts/chain/chain_stage.sh`).
