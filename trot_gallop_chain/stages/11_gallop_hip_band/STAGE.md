# 11_gallop_hip_band

**The gallop of version 10** (`policy/nets/gallop_6_to_6p5_ms.pt`, also `submission/final_weights.pt`). Fine-tune of
stage 10 `model_200`, stage 10's knobs plus a hip-angle band penalty against hip tuck-in (`GATE_W_HIPBAND` -10, band 9
degrees).

- Checkpoint: `model_100` (warm start sha256 in `experiment.json` = stage 10 `model_200`).
- Knobs: `knobs.txt`, `experiment.json`; parameters in `params/` (`agent.yaml` is `submission/agent.yaml`); code
  `../../code` with `source_snapshot/`.
