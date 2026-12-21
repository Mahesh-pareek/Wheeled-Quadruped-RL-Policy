# 12: gallop forward tracking, low teacher

Fine-tune of stage 11 `model_100`, stage 11's knobs plus: forward-tracking reward weight 8 (`STRIDE_W_TRACKX`, was 4) and
an action anchor to the trot of stage 09a below the gallop band (`STRIDE_LOW_TEACHER`, the low teacher). 300 iterations.

- Checkpoint: `model_150` (warm start of stage 13; warm start sha256 in `experiment.json` = stage 11 `model_100`).
- Knobs: `knobs.txt`, `experiment.json`; parameters in `params/`; code `../../code/`, with stage 11's `bench_motor.py` and
  `rewards.py` (`../11_gallop_hip_band/changed_code/`) and this stage's `env_cfg.py` in `changed_code/` (stage 11's plus an
  optional forward-tracking kernel width knob, `STRIDE_TRACKX_K`, not set in this run).
- To rerun, put stage 10's bank at `../../code/warm/bank_trot_handover.pt`, stage 09a `checkpoints/model_50.pt` at
  `../../code/warm/RLa_50.pt` (the low teacher) and `final_policy/nets/stride_sprint_above_6p25_ms.pt` at the
  `STRIDE_TEACHER_TS` path in `knobs.txt`.
- Tracking loop (gait steps and the 31-case robustness suite `../../eval/suites/robust_suite.json`), against stage 11
  `model_100`: falls 1 / 31 (was 3), on-ground wheel time above 35 rad/s 0.50 % (was 1.22 %), leg saturation
  0.157 / 0.228 at commands <= 6 / above 6 (was 0.222 / 0.361), hip tuck-in p95 0.291 rad (was 0.701). Slower in the
  gallop band: 4.64 m/s at command 6.5 and 6.25 at 7 (was 6.34 and 6.32).
