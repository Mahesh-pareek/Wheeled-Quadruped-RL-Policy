# 05: speed

Fine-tune of stage 04 `model_600` with the speed-up recipe: progress weight 3.0, speed cap 7.5, top command band 5-7.5 m/s. Checkpoint `model_350`.

- Knobs: `experiment.json` (`campaign_variables`); parameters in `params/`.
- Code: `../../code/`, with this stage's own versions of the files it changed in `changed_code/`. See the lineage table in `../../README.md`.
