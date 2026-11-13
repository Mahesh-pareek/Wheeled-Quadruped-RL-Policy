# spike600: the code that trained it

`code/` is the training tree exactly as it was in the run's folder when the run started: `iterations/` (task modules),
`scripts/` (`scripts/mjlab/train.py` trainer, `scripts/chain/chain_stage.sh` stage recipes, sim and eval helpers),
`xterra_loco/` (robot and mjlab task package), `pyproject.toml`, `requirements.txt`.

**How exact:** copied from the training folder, whose last code edit (12 Nov 21:01) is before the run started (12 Nov 21:59).
Changed for this repo, without changing behaviour: names, machine paths and job wording in comments and docstrings
(the Python files whose code differs from the repo's own copy were checked to have identical syntax trees, ignoring
comments and docstrings), the stage-script folder renamed `scripts/chain/`, and job-submission / launcher files removed.
Left out: the 30 mesh files (byte-identical to the repo's `xterra_loco/mjlab/assets/dhav1w/meshes/`, sha256 in
`code/MESHES.sha256`) and the asset LICENSE (the repo's copy applies).
Real code differences from the repo's top-level copy: older `iterations/hard_conditions.py` and `iterations/it17_fastcap/commands.py`, and its own `chain_stage.sh`.

**Run** (from this folder):
```
cp -r ../../../xterra_loco/mjlab/assets/dhav1w/meshes code/xterra_loco/mjlab/assets/dhav1w/
(cd code && sha256sum -c MESHES.sha256)
cd code && CHAIN_TAG=spike HARD=1 bash scripts/chain/chain_stage.sh spike_a ../../it21b/model_1600.pt 4096 cuda:0
```
