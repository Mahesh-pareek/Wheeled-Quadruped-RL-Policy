# 13_pushes_1p6_exported_gallop (run name: sg2_skp16)

Random pushes 1.1 -> 1.6 m/s. Exported as `policy/nets/gallop.pt`. Same stage as `gallop_chain/stages/13_pushes_1p6/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../12_commands_up_to_8p5/model_2400.pt
- **Code:** the code of `gallop_chain/stages/13_pushes_1p6/` (this branch's code + that folder's `code.patch`), then `gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it17_a`, 2401 iterations, picked `model_2400`
- **Run folder:** `2026-11-28_15-21-18_skp16_it17_a`
- **Checkpoint:** stored as `submission/final_weights.pt` (not repeated here), sha256 `fd636ec7d34f73bce0a758d7f0bb3c7c55eda0e297a450181aaa0f1c8d264602`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Export:** `iterations/it10_heading/make_submission.py submission/final_weights.pt gallop_chain/sideways_retrain/13_pushes_1p6_exported_gallop/params sideways_gallop --sym 0 --vx 8.5`, (writes `submissions/final/sideways_gallop/`), then `python policy/hip_clamp.py submissions/final/sideways_gallop <out dir> 25` (hip side-joint targets held to +-25 deg); the result equals `policy/nets/gallop.pt` (checked: max action difference 0).

- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1
```

- **Exact knobs:** the line in `gallop_chain/stages/13_pushes_1p6/STAGE.md`, unchanged (as printed by `scripts/chain/chain_stage.sh`).
