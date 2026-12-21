# 06: tracking 3-5 m/s

Fine-tune of stage 05 `model_350` with the top command band widened to 3-7.5 m/s (was 5-7.5), for better tracking at 3-5 m/s. Checkpoint `model_100`.

- Knobs: `experiment.json` (`campaign_variables`); parameters in `params/`.
- Code: `../../code/`, with this stage's own versions of the files it changed in `changed_code/`. See the lineage table in `../../README.md`.
