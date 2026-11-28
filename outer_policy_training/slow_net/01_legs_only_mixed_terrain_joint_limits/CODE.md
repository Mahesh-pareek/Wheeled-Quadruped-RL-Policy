# v5lim: model, params and the code that trained it

| path | what |
|---|---|
| `params/` | the params of the final checkpoint `model_3999.pt` (4000 iterations, from scratch; not stored, sha256 in `../README.md`): its env / agent / deploy params |
| `code/` | the legs-only task code of this run: `register.py`, `train.py`, `acs_command.py`, `speed_curriculum.py`, `wheel_lock.py`, `play.py`, `scripts/` |

**How exact:** reconstructed. The launcher did not save code snapshots at this version, so `code/` was rebuilt
from file-history backups of the working copy (same files as `iterations/legs_v5lim/` on the `legs-only-locked/version-6w5_2026-11-04_22-06-35` branch, with names, machine-specific
wording and the job file removed). Checked: `../02_legs_only_no_veering/code/verify_cfg.py` rebuilds the task from `code/` on this
repo's shared code and compares it with `params/env.yaml`: 31 of 31 reward terms, wheel armature, wheel action scale
and curriculum match. Function bodies and `scripts/train_legs_only.sh` are not covered by that check.

**Run:** `code/` expects to sit two levels below the repo root.
```
cp -r slow_net/01_legs_only_mixed_terrain_joint_limits/code iterations/legs_v5lim
LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15 \
RUN_NAME=legs_v5lim MAX_ITER=4000 FOREGROUND=1 iterations/legs_v5lim/scripts/train_legs_only.sh
# config check:
python iterations/legs_v6w5/verify_cfg.py iterations/legs_v5lim slow_net/01_legs_only_mixed_terrain_joint_limits/params/env.yaml legs_v5lim \
  LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15
```
