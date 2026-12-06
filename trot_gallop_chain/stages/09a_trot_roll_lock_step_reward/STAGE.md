# 09a: trot roll-lock step reward

**The trot of the previous version 10 build** (then `final_policy/nets/trot_2p8_to_6_ms.pt`; the low teacher of stages 12-14). Fine-tune of stage 08 `model_299` (the initial trot), 50
iterations used of the run: a stepping reward at forward commands of 2.8 m/s and up (`STRIDE_STEP_W` 2.0,
`STRIDE_STEP_AIR` 0.05, `STRIDE_STEP_VMIN` 2.8) against the rolling lock (wheels near their 33 rad/s cap, no stepping,
about 2.4 m/s).

- Checkpoint: `model_50` (warm start sha256 in `experiment.json` = stage 08 `model_299`).
- Knobs: `knobs.txt`, `experiment.json`; parameters in `params/`; code `../../code/` (this stage ran it unchanged).
