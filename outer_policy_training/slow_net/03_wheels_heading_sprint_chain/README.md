# it21b: spike600's parent

`model_1600.pt` (not stored; sha256 in `../README.md`) is it21_b model 1600 from chain r3, the slow net's training chain started from
legs-only v6w5. `params/` is that run's.

## Lineage
v6w5 model_2999 (`slow_net/02_legs_only_no_veering/`) -> it10_sfw (model_500) -> it11_b (600) -> it16_c (1500) -> it17_a (2400)
-> it18_f (300) -> it21_b (1600). All stages trained on the current `dhav1w.xml` (lower wheel inertia).
it11_b to it21_b ran on exactly the code below. it10_sfw ran earlier the same day, before two edits
(`iterations/hard_conditions.py` and the hard-condition hook in `iterations/it10_heading/register.py`); both are
inactive for it10_sfw, which gets no hard knobs.

## Retrain
From the rebuilt tree, one stage at a time, each from the previous stage's checkpoint:
```
CHAIN_TAG=v6w5chain_r3 HARD=1 bash scripts/chain/chain_stage.sh it10_sfw <v6w5 model_2999.pt> 4096 cuda:0
CHAIN_TAG=v6w5chain_r3 HARD=1 bash scripts/chain/chain_stage.sh it11_b logs/chain/v6w5chain_r3/it10_sfw.pt 4096 cuda:0
# then it16_c, it17_a, it18_f, it21_b the same way
```

## Code

The exact tree it trained with is the repo root plus this folder's `code_overrides/` (23 files, the ones that differ
from the root). `TREE.sha256` lists all 179 files of that tree (code, robot model and the 30 meshes), so a rebuild
proves itself:
```
bash slow_net/rebuild_tree.sh 03_wheels_heading_sprint_chain /tmp/tree_03     # from the repo root; ends with "all match TREE.sha256"
```
The tree was copied from the run's training folder, whose last code edit came before the run started (last edit 11 Nov 14:01; it11_b started 15:38). Only
comments, docstrings, names and machine paths were cleaned (Python files whose text changed were checked to have
identical syntax trees, ignoring comments and docstrings); the stage-script folder is `scripts/chain/`; job-submission
files are left out. If the root code is edited later, the rebuild reports the changed files as FAILED.
Overrides that matter for training: older `iterations/self_clearance.py`, `iterations/hard_conditions.py`, `iterations/it17_fastcap/commands.py`, `iterations/eval_ckpt.py`, `xterra_loco/deploy/mjlab_writer.py` and the chain's `scripts/chain/chain_stage.sh`. The rest (older simulator driver, scene files, README, warm-start params,
`requirements.txt` without Pillow, `pyproject.toml` without the `iterations` package) are not used by training.
