# 09b: gait schedule and sprint teacher

Fine-tune of stage 08 `model_299` (the initial trot), 300 iterations: gait-phase rewards from touchdown events (trot ->
bound -> gallop over 6.0-6.6 m/s, flight reward) and an action anchor to version 9's sprint net (`final_policy/nets/stride_sprint_above_6p25_ms.pt`; `teacher/` is a copy of it, listed in `COPIES.tsv`) at forward
commands of 6.5 m/s and up.

- Checkpoints: `model_100`, `model_150`, `model_299` (`model_299` is the warm start of stage 10).
- Knobs: `knobs.txt` (launch line and full knob line) and `experiment.json` (`campaign_variables`); parameters in `params/`.
- Code: `../../code` (`run_gait.sh`, case `GT`); `changed_code/` holds this run's own
  `gait_sched.py` and `regularizer.py` (earlier than `../../code/`). See the lineage table in `../../README.md`.
