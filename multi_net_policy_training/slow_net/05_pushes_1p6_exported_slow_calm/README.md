# spikepush600: the slow net of speed bands v2

`model_600.pt` (not stored; sha256 in `../README.md`) is spike600 fine-tuned with stronger training pushes; `params/` is from the resumed run (its env.yaml
shows the ±1.6 push range). The slow net in `submission/final.pt` (`policy/nets/slow_calm.pt`) is its sideways re-run, `../../slow_net_sideways/07_pushes_1p6_exported_slow_calm/`.

## Recipe
- **Parent:** `../04_spike_thigh_clearance/model_600.pt` (not stored).
- **Recipe:** spike600's recipe plus one knob, `XT_PUSH_XY=1.6`: the random push velocity range in x and y goes from
  ±1.1 to ±1.6 m/s (the arena's 300 N x 0.15 s shove on the ~33 kg robot is about 1.4 m/s). The router uses this net
  only at 2.5 m/s and below, where spike600 was weakest to shoves.
- **Stage:** `spike_push` in `scripts/chain/chain_stage.sh`, 4096 envs, trained 0-400, then resumed to 800.
- **Pick:** checkpoints 200 / 400 / 600 / 800 were each built into the router (switch 2.0 / 2.5) and run on the whole
  arena (L0a-L4mid, seeds 42 and 43). Falls (L0a-L3, s42 / s43): 200: 36 / 44, 400: 29 / 35, 600: 25 / 26,
  800: 36 / 33 (spike600: 36 / 39). 600 was picked.

## Retrain (exact sequence)
From the rebuilt tree, whose `chain_stage.sh` is the one that ran (`spike_push` with PICK=400):
```
CHAIN_TAG=spike_push HARD=1 bash scripts/chain/chain_stage.sh spike_push <spike600 model_600.pt> 4096 cuda:0       # 0-400
CHAIN_TAG=spike_push HARD=1 bash scripts/chain/chain_stage.sh spike_push <spike600 model_600.pt> 4096 cuda:0 801   # resumes 400-800
```
The second call finds the stage's own run at model_400 and resumes it to 800. Its stage output is model_800; the pick
is `model_600.pt` in the same run folder. On resume rsl_rl restores the iteration counter, so the anchor weight
(`iterations/it16_sprint/rl.py`: 1 - it/300, floor 0.2) is computed from 400 on; it sits at its floor from iteration 240
either way. The root `chain_stage.sh` instead trains 601 iterations in one call: same recipe and anchor, but the
random-number streams and environment states do not restart at 400, so the result is close, not identical.

## Export
```
python iterations/it10_heading/make_submission.py model_600.pt params spikepush600 --add_gI 12 --vx 7.0
python iterations/it10_heading/strip_debug.py submissions/final/spikepush600/policy.pt ../policy/nets/slow_calm.pt
```
deploy.yaml: vx -0.5..7.0, the rest identical to Stride v3's contract (the router checks this).

## Code

The exact tree it trained with is the repo root plus this folder's `code_overrides/` (23 files, the ones that differ
from the root). `TREE.sha256` lists all 181 files of that tree (code, robot model and the 30 meshes), so a rebuild
proves itself:
```
bash slow_net/rebuild_tree.sh 05_pushes_1p6_exported_slow_calm /tmp/tree_05     # from the repo root; ends with "all match TREE.sha256"
```
The tree was copied from the run's training folder, whose last code edit came before the run started (last edit 13 Nov 17:03; runs started 17:34 and 18:44). Only
comments, docstrings, names and machine paths were cleaned (Python files whose text changed were checked to have
identical syntax trees, ignoring comments and docstrings); the stage-script folder is `scripts/chain/`; job-submission
files are left out. If the root code is edited later, the rebuild reports the changed files as FAILED.
Overrides that matter for training: older `iterations/hard_conditions.py`, `iterations/it17_fastcap/commands.py`, `iterations/self_clearance.py`, `iterations/knee_margin.py`, `xterra_loco/deploy/mjlab_writer.py` and `scripts/chain/chain_stage.sh` as run (`spike_push` with PICK=400). The rest (older simulator driver, scene files, README, warm-start params,
`requirements.txt` without Pillow, `pyproject.toml` without the `iterations` package) are not used by training.
