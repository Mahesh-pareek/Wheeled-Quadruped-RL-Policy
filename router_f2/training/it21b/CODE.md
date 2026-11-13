# it21b: the code that trained it

`code/` is the training tree exactly as it was in the run's folder when the run started: `iterations/` (task modules),
`scripts/` (`scripts/mjlab/train.py` trainer, `scripts/chain/chain_stage.sh` stage recipes, sim and eval helpers),
`xterra_loco/` (robot and mjlab task package), `pyproject.toml`, `requirements.txt`.

**How exact:** copied from the training folder, whose last code edit (11 Nov 14:01) is before the run started (it11_b at 15:38; it16_c, it17_a, it18_f and it21_b followed in the same chain).
Changed for this repo, without changing behaviour: names, machine paths and job wording in comments and docstrings
(the Python files whose code differs from the repo's own copy were checked to have identical syntax trees, ignoring
comments and docstrings), the stage-script folder renamed `scripts/chain/`, and job-submission / launcher files removed.
Left out: the 30 mesh files (byte-identical to the repo's `xterra_loco/mjlab/assets/dhav1w/meshes/`, sha256 in
`code/MESHES.sha256`) and the asset LICENSE (the repo's copy applies).
Real code differences from the repo's top-level copy: older `iterations/self_clearance.py`, `iterations/hard_conditions.py`, `iterations/it17_fastcap/commands.py`, `iterations/eval_ckpt.py`, and a `chain_stage.sh` with only the chain stages.

**Run** (from this folder):
```
cp -r ../../../xterra_loco/mjlab/assets/dhav1w/meshes code/xterra_loco/mjlab/assets/dhav1w/
(cd code && sha256sum -c MESHES.sha256)
cd code && CHAIN_TAG=v6w5chain_r3 HARD=1 bash scripts/chain/chain_stage.sh it11_b <it10_sfw model_500> 4096 cuda:0   # then it16_c, it17_a, it18_f, it21_b, each from the previous stage's pick
```

**Chain r3 (the it21b lineage):** v6w5 model_2999 -> it10_sfw (model_500) -> it11_b (600) -> it16_c (1500) -> it17_a
(2400) -> it18_f (300) -> it21_b (1600) = `model_1600.pt` here (md5 43abfae9), `params/` from that run. it11_b to it21_b
ran on exactly this code. it10_sfw ran earlier the same day, before two edits: `iterations/hard_conditions.py` and the
hard-condition hook in `iterations/it10_heading/register.py`. Both are inactive for it10_sfw (it gets no hard knobs).
