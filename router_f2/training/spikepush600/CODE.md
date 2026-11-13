# spikepush600: the code that trained it

`code/` is the training tree exactly as it was in the run's folder when the run started: `iterations/` (task modules),
`scripts/` (`scripts/mjlab/train.py` trainer, `scripts/chain/chain_stage.sh` stage recipes, sim and eval helpers),
`xterra_loco/` (robot and mjlab task package), `pyproject.toml`, `requirements.txt`.

**How exact:** copied from the training folder, whose last code edit (13 Nov 17:03) is before the run started (13 Nov 17:34 (resumed 18:44)).
Changed for this repo, without changing behaviour: names, machine paths and job wording in comments and docstrings
(the Python files whose code differs from the repo's own copy were checked to have identical syntax trees, ignoring
comments and docstrings), the stage-script folder renamed `scripts/chain/`, and job-submission / launcher files removed.
Left out: the 30 mesh files (byte-identical to the repo's `xterra_loco/mjlab/assets/dhav1w/meshes/`, sha256 in
`code/MESHES.sha256`) and the asset LICENSE (the repo's copy applies).
Real code differences from the repo's top-level copy: only `scripts/chain/chain_stage.sh` (stage `spike_push` as run: PICK=400, later resumed with ITERS=801).

**Run** (from this folder):
```
cp -r ../../../xterra_loco/mjlab/assets/dhav1w/meshes code/xterra_loco/mjlab/assets/dhav1w/
(cd code && sha256sum -c MESHES.sha256)
cd code && CHAIN_TAG=spike_push HARD=1 bash scripts/chain/chain_stage.sh spike_push ../../spike600/model_600.pt 4096 cuda:0 801
```
