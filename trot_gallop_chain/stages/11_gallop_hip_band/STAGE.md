# 11: gallop hip band

**The gallop of the previous version 10 build** (then `final_policy/nets/gallop_6_to_6p5_ms.pt`; warm start of stage 12). Fine-tune of
stage 10 `model_200`, stage 10's knobs plus a hip-angle band penalty against hip tuck-in (`GATE_W_HIPBAND` -10, band 9
degrees).

- Checkpoint: `model_100` (warm start sha256 in `experiment.json` = stage 10 `model_200`).
- Knobs: `knobs.txt`, `experiment.json`; parameters in `params/`; code
  `../../code/`, with this stage's own `bench_motor.py`, `env_cfg.py` and `rewards.py` in `changed_code/`.
