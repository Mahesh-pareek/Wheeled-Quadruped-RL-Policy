# slow_net: the slow-net lineage's code and recipes

The original slow-net lineage: five stages, each warm-started from the one before. The slow net in
`submission/final.pt` (`final_policy/nets/slow_rolling_below_3_ms.pt`) is this lineage re-run from scratch with sideways
tracking (`../slow_net_sideways/`), and the shove net (`final_policy/nets/slow_shove_recovery_below_3_ms.pt`) is this lineage
retrained on the current robot model (`final_policy/training/slow_shove_01_retrained_current_robot/`, then
`final_policy/training/slow_shove_02_final/`). Both ran the code kept here, so this folder holds the code and recipe of every
stage. Its own checkpoints are in no network's ancestry in `final.pt` and are not stored (sha256 below).

Folders are numbered in training order. The run name is the name the saved configs, logs and older documents use.

| folder | run name | what the stage did |
|---|---|---|
| `01_legs_only_mixed_terrain_joint_limits/` | v5lim | from scratch: legs only (wheels held still), mixed flat and uneven ground, joint-limit penalties; 4000 iterations |
| `02_legs_only_no_veering/` | v6w5 | 01 plus yaw-rate, yaw-hold and hip-abduction mirror terms, so it stops veering; 3000 iterations |
| `03_wheels_heading_sprint_chain/` | it21b | the chain that frees the wheels and adds heading, hard conditions and sprint stages (it10_sfw, it11_b, it16_c, it17_a, it18_f, it21_b) |
| `04_spike_thigh_clearance/` | spike600 | 03 plus self-clearance between the trunk's front spikes and the front thighs; 600 iterations |
| `05_pushes_1p6_exported_slow_calm/` | spikepush600 | 04 with stronger training pushes (±1.6 m/s); checkpoint 600 |

## Lineage
```
01 (from scratch, 4000 it) → 02 (3000 it) → 03: it10_sfw → it11_b → it16_c → it17_a → it18_f → it21_b (1600) → 04 (600) → 05 (600)
```
Stages 01 and 02 trained on the challenge's earlier `dhav1w.xml` (wheel inertia 0.0012 / 0.0022 kg m², before the
4 Nov update). This repo has the newer one (0.0007 / 0.0012), so a retrain of 01 or 02 here uses lighter wheels. Every
stage from 03 on trained on the newer model.

## Documents
- Each stage folder has its run's `params/` and a README with the recipe and the retrain commands.
- `LEGS_ONLY_HISTORY.md`: the runs that led to 01 and 02, and what was learned.

## Code and rebuild (stages 03-05)
Each of stages 03-05 trained on a copy of this repo's code that differs from it in a few files. The stage folder holds
those files: `code_overrides/` (the tree's files that differ from `multi_net_policy_training/`) and the stage's own
`chain_stage.sh` (in the tree at `scripts/chain/chain_stage.sh`). `TREE.sha256` lists every file of the tree (code,
robot model, meshes). From `multi_net_policy_training/`:
```
bash slow_net/rebuild_tree.sh <stage folder> <out_dir>     # ends with "all match TREE.sha256"
```
rebuilds the tree and checks every file. An edit of the repo's code since then shows up as a FAILED line.

| stage | tree files | last code edit before the run | overrides that matter for training |
|---|---|---|---|
| 03 | 149 | 11 Nov 14:01 (it11_b started 15:38) | older `iterations/self_clearance.py`, `iterations/hard_conditions.py`, `iterations/it17_fastcap/commands.py`, `xterra_loco/deploy/mjlab_writer.py`, `chain_stage.sh` |
| 04 | 150 | 12 Nov 21:01 (run started 21:59) | as 03, plus `iterations/knee_margin.py` and its own `chain_stage.sh` |
| 05 | 151 | 13 Nov 17:03 (runs started 17:34 and 18:44) | as 04, with `chain_stage.sh` as run (`spike_push` with PICK=400) |

The trees were copied from each run's training folder. Only comments, docstrings, names and machine paths were cleaned
(Python files whose text changed were checked to have identical syntax trees, ignoring comments and docstrings), and
job-submission files were left out. The other overrides (an older simulator driver, scene files, the warm-start params
under `iterations/it10_heading/`, `requirements.txt` without Pillow, `pyproject.toml` without the `iterations` package)
are not used by training. The trees' older copies of two READMEs are not kept and are left out of the check.

## Checkpoints (not stored)

| stage | checkpoint | sha256 |
|---|---|---|
| 01 | `model_3999.pt` | `e54baa5808e3b910e4a45d550014e62ca90dc8220342170b049bbb2ae1c91715` |
| 02 | `model_2999.pt` | `610d6636bc728b06e12ce491e213ff18391f7854438db40217d5d0ddca74cca4` |
| 03 | `model_1600.pt` | `d6259c16ef7adb3104a5ffe40704c9d717b1af9b9ff1f3873c09b3770bda7563` |
| 04 | `model_600.pt` | `a163cd6c28f3cc98e11151cb26d4f43d251b6a2a3de3ac4076576b70d000e64a` |
| 05 | `model_600.pt` | `8b31d7d503b0c0992e15a7fee525af7f0ee2f14a3f17e19f107ec8e786c51ee6` |
