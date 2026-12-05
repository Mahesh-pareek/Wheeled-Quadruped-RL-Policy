# 09_gait_schedule_sprint_teacher

Fine-tune of stage 08 `model_299` (the initial trot), 300 iterations: gait-phase rewards from touchdown events (trot ->
bound -> gallop over 6.0-6.6 m/s, flight reward) and an action anchor to version 9's sprint net (`teacher/`) at forward
commands of 6.5 m/s and up.

- Checkpoints: `model_100`, `model_150`, `model_299` (`model_299` is the warm start of stage 10).
- Knobs: `knobs.txt` (launch line and full knob line) and `experiment.json` (`campaign_variables`); parameters in `params/`.
- Code: `../../code` (`run_gait.sh`, case `GT`); `source_snapshot/` holds the `stride_control` files this run used
  (an earlier `gait_sched.py` and `regularizer.py` than `../../code`). See the lineage table in `../../README.md`.
