# 07: payload more often

Fine-tune of stage 06 `model_100` with the payload on 60 % of resets (was 35 %), so 12 kg sudden starts drive instead of locking. Checkpoint `model_299`.

- Knobs: `experiment.json` (`campaign_variables`); parameters in `params/`.
- Code: `../../code/`, with this stage's own versions of the files it changed in `changed_code/`. See the lineage table in `../../README.md`.
