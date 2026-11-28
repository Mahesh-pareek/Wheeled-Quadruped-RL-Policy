# spike600: spikepush600's parent

`model_600.pt` (not stored; sha256 in `../README.md`) is it21b fine-tuned for 600 iterations; `params/` is the run's. It was the slow net of the v1 and v2
routers.

## Recipe
- **Parent:** `../03_wheels_heading_sprint_chain/model_1600.pt` (not stored).
- **Recipe:** it21_b's recipe unchanged (it20_cheetah task, 7.0 m/s ceiling, hard knobs XTH_MOTOR_MIN 0.85 / LOWGRIP
  0.25 / SIDECOLL -5 / SIDECLEAR -1 / HEAVY 0.2, XTC_W -1.0, anchor to the parent 1.0 -> 0.2 over 300 iterations, LR
  1e-4) plus one knob, `XTC_SPIKE=1` (`iterations/self_clearance.py`): the 8 trunk-front-spike x front-thigh pairs are
  added to the 1.5 cm self-clearance penalty (296 -> 304 pairs).
- **Stage:** `spike_a` in `scripts/chain/chain_stage.sh`, 600 iterations, 4096 envs.
- **Pick:** checkpoints 200 / 400 / 600 compared on arena L0a + L0b + L1 (seed 43, fall-guard rule in
  `arena/README.md`); 600 picked.
- **Check:** the training clearance is never more than 3.4 mm above the exact box-box distance over a hip-adduction x
  thigh sweep (penalty starts at 2 cm); all 32 touching poses are penalised.
- **Result:** spike-thigh self-contacts in the arena 16 -> 4 (seed 42) and 12 -> 0 (seed 43); unsafe runs 72 -> 45 /
  73 -> 47 against it21b, falls tied.

## Retrain
From the rebuilt tree: `CHAIN_TAG=spike HARD=1 bash scripts/chain/chain_stage.sh spike_a <it21b model_1600.pt> 4096 cuda:0`

## Export (as for the v1 / v2 routers)
```
python iterations/it10_heading/make_submission.py model_600.pt params spike600 --add_gI 12 --vx 7.0
python iterations/it10_heading/strip_debug.py submissions/final/spike600/policy.pt spike600_policy.pt
```

## Code

The exact tree it trained with is the repo root plus this folder's `code_overrides/` (23 files, the ones that differ
from the root). `TREE.sha256` lists all 180 files of that tree (code, robot model and the 30 meshes), so a rebuild
proves itself:
```
bash slow_net/rebuild_tree.sh 04_spike_thigh_clearance /tmp/tree_04     # from the repo root; ends with "all match TREE.sha256"
```
The tree was copied from the run's training folder, whose last code edit came before the run started (last edit 12 Nov 21:01; run started 21:59). Only
comments, docstrings, names and machine paths were cleaned (Python files whose text changed were checked to have
identical syntax trees, ignoring comments and docstrings); the stage-script folder is `scripts/chain/`; job-submission
files are left out. If the root code is edited later, the rebuild reports the changed files as FAILED.
Overrides that matter for training: older `iterations/hard_conditions.py`, `iterations/it17_fastcap/commands.py`, `iterations/self_clearance.py`, `iterations/knee_margin.py`, `xterra_loco/deploy/mjlab_writer.py` and its own `scripts/chain/chain_stage.sh`. The rest (older simulator driver, scene files, README, warm-start params,
`requirements.txt` without Pillow, `pyproject.toml` without the `iterations` package) are not used by training.
