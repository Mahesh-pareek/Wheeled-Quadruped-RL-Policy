# slow_net: how the slow net in `submission/final.pt` was trained

The slow net (`policy/nets/slow_calm.pt`) drives below 2.0 m/s. It is the last of five stages, each warm-started from
the one before. Folders are numbered in training order; the run name each stage was trained under is in brackets, and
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
- Each stage folder has its checkpoint, `params/` and a README with the recipe. Stages 03 to 05 also have
  `TREE.sha256` and `code_overrides/`; `bash slow_net/rebuild_tree.sh <folder> <out_dir>` (from `outer_policy_training/`)
  rebuilds the code tree a stage trained with (every file the run loads, byte-exact) and checks every file.
