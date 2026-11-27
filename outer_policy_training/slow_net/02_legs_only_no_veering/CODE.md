# v6w5: model, params and the code that trained it

| path | what |
|---|---|
| `model_2999.pt`, `params/` | final checkpoint (3000 iterations, warm start `../01_legs_only_mixed_terrain_joint_limits/model_3999.pt`) and its params |
| `code/` | the legs-only task code of this run (v5lim's files + `yaw_rewards.py`, `scripts/calib_rewards.py`) and `verify_cfg.py` |

**How exact:** reconstructed, like v5lim's (same files as `iterations/legs_v6w5/` on the `legs-only-locked/version-6w5_2026-11-04_22-06-35` branch, with names, machine-specific
wording and the job file removed). Checked: `code/verify_cfg.py` rebuilds the task from `code/` on this repo's shared
code and compares it with `params/env.yaml`: 34 of 34 reward terms, wheel armature, wheel action scale and curriculum
match; a wrong run name gives 2 mismatches, as it should. Function bodies and the launcher are not covered.

**Run:** `code/` expects to sit two levels below the repo root.
```
cp -r slow_net/02_legs_only_no_veering/code iterations/legs_v6w5
K="LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15 LEGS_YAW_FIX=1 LEGS_W_YAWRATE=-0.5 LEGS_W_YAWHOLD=-1.5 LEGS_W_ABAD=-0.5 LEGS_X_MIN=3.0"
env $K WARM_START=slow_net/01_legs_only_mixed_terrain_joint_limits/model_3999.pt RUN_NAME=legs_v6w5 MAX_ITER=3000 FOREGROUND=1 \
  iterations/legs_v6w5/scripts/train_legs_only.sh
# config check:
python iterations/legs_v6w5/verify_cfg.py iterations/legs_v6w5 slow_net/02_legs_only_no_veering/params/env.yaml legs_v6w5 $K
```
The run name must be `legs_v6w5`: `register.py` selects the command-relative yaw terms by run name.
