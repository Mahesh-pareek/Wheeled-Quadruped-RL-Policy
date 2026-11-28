# 09_calf_limits_and_anchor_removed (run name: sg2_skspeed)

Calf/knee limits and parent anchor removed. From here the sideways weight falls with the forward command. Same stage as `gallop_chain/stages/09_calf_limits_and_anchor_removed/` with sideways tracking added; every printed setting matches that stage.

- **Parent:** ../08_speed_cap_7_sideways_tracking/model_2400.pt
- **Code:** the code of `gallop_chain/stages/09_calf_limits_and_anchor_removed/` (this branch's code), then `gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` and `gallop_chain/sideways_retrain/side_track.patch` applied (its two-line hook at the start of `hard_conditions.apply`).
- **Driver stage:** `it17_a`, 2401 iterations, picked `model_2400`
- **Run folder:** `2026-11-28_08-01-09_skspeed_it17_a`
- **Checkpoint:** `model_2400.pt`, sha256 `15adafbb5c9119e721dcabc29431ec5d7c7b9837ed30bbc146b150dcb073a66b`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Sideways knobs** (environment, read by `iterations/side_track.py`; not part of the printed line):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1
```

- **Exact knobs:** the line in `gallop_chain/stages/09_calf_limits_and_anchor_removed/STAGE.md`, unchanged (as printed by `scripts/chain/chain_stage.sh`).
