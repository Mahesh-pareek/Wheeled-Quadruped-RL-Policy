# slow_net: the slow-net lineage's code and recipes

The original slow-net lineage: five stages, each warm-started from the one before. Its last stage, spikepush600, was
the slow net of speed bands v2. The slow net in `submission/final.pt` is this lineage re-run from scratch with
sideways tracking (`../slow_net_sideways/`), and the shove net is this lineage retrained on the current robot model
(below). Both ran the code kept here, so this folder holds the code and recipe of every stage; its own checkpoints
are in no network's ancestry in `final.pt` and are not stored (sha256 below). Folders are numbered in training order; the run name each stage was trained under is in brackets, and
it is the name the saved configs, logs and older documents use.

| folder | run name | what the stage did |
|---|---|---|
| `01_legs_only_mixed_terrain_joint_limits/` | v5lim | from scratch: legs only (wheels held still), mixed flat and uneven ground, joint-limit penalties; 4000 iterations |
| `02_legs_only_no_veering/` | v6w5 | 01 plus yaw-rate, yaw-hold and hip-abduction mirror terms, so it stops veering; 3000 iterations |
| `03_wheels_heading_sprint_chain/` | it21b | the end of the chain that frees the wheels and adds heading, hard conditions and sprint stages (it10_sfw, it11_b, it16_c, it17_a, it18_f, it21_b) |
| `04_spike_thigh_clearance/` | spike600 | 03 plus self-clearance between the trunk's front spikes and the front thighs; 600 iterations |
| `05_pushes_1p6_exported_slow_calm/` | spikepush600 | 04 with stronger training pushes (±1.6 m/s); exported as `policy/nets/slow_calm.pt` |

The shove net that takes over during shoves is this lineage retrained on the current robot model, then fine-tuned:
`policy/training/slow_shove_01_retrained_current_robot/` and `policy/training/slow_shove_02_final/`.

- `LEGS_ONLY_STAGES.md`: stages 01 and 02, how to retrain them.
- `LEGS_ONLY_HISTORY.md`: the runs that led to 01 and 02, and what was learned.
- Each stage folder has its run's `params/` and a README with the recipe. Stages 03 to 05 also have
  `TREE.sha256` and `code_overrides/`; `bash slow_net/rebuild_tree.sh <folder> <out_dir>` (from `multi_net_policy_training/`)
  rebuilds the code tree a stage trained with (every file the run loads, byte-exact) and checks every file.

## Checkpoints (not stored)

| stage | checkpoint | sha256 |
|---|---|---|
| 01 v5lim | `model_3999.pt` | `e54baa5808e3b910e4a45d550014e62ca90dc8220342170b049bbb2ae1c91715` |
| 02 v6w5 | `model_2999.pt` | `610d6636bc728b06e12ce491e213ff18391f7854438db40217d5d0ddca74cca4` |
| 03 it21b | `model_1600.pt` | `d6259c16ef7adb3104a5ffe40704c9d717b1af9b9ff1f3873c09b3770bda7563` |
| 04 spike600 | `model_600.pt` | `a163cd6c28f3cc98e11151cb26d4f43d251b6a2a3de3ac4076576b70d000e64a` |
| 05 spikepush600 | `model_600.pt` | `8b31d7d503b0c0992e15a7fee525af7f0ee2f14a3f17e19f107ec8e786c51ee6` |
