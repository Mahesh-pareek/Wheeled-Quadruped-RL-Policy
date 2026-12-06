# 13: gallop tracking, low teacher up to 5.5 m/s

Fine-tune of stage 12 `model_150`, stage 12's knobs plus `STRIDE_LOW_VMAX` 5.5 (the low teacher's anchor stops at
5.5 m/s instead of the gallop band's lower edge). 300 iterations.

- Checkpoint: `model_100` (warm start of stage 14; warm start sha256 in `experiment.json` = stage 12 `model_150`).
- Knobs: `knobs.txt`, `experiment.json`; parameters in `params/`; code as stage 12 (`../12_gallop_forward_tracking_low_teacher/changed_code/`).
  To rerun, set up `code/warm/` as for stage 12 and put stage 12 `checkpoints/model_150.pt` at `code/warm/TC_150.pt`.
- Tracking loop, against stage 12 `model_150`: falls 2 / 31 (was 1), wheel time above 35 rad/s 0.47 %, leg saturation
  0.148 / 0.244, hip tuck-in p95 0.329 rad; gallop band back up: 5.53 m/s at command 6.5, 6.53 at 6.75, 6.60 at 7.
