# legs_only: stage 0 of the slow net's lineage

Stage 0 trains a pure leg gait: the wheels are held at zero velocity (wheel armature 20, wheel action scale 0), so the
policy learns to walk and bound on its legs before later stages unlock the wheels. Task id
`xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0`, with an adaptive forward-speed command and a tracking-based speed
ceiling, mixed flat / uneven terrain, joint-limit penalties and (v6w5) yaw and abduction-mirror terms.

## Lineage
```
v5lim (from scratch, 4000 it) ──warm start──> v6w5 (3000 it) ──> it10_sfw ──> it11_b ──> it16_c ──> it17_a
      01_legs_only_mixed_terrain_joint_limits/                           02_legs_only_no_veering/        ──> it18_f ──> it21_b (it21b) ──> spike600 ──> spikepush600
                                                                       slow_net//*            (slow net of final.pt)
```
From it10_sfw on, the chain is in `scripts/chain/chain_stage.sh`; see [`router_build/README.md`](../router_build/README.md).

## Folders
| path | what |
|---|---|
| `01_legs_only_mixed_terrain_joint_limits/` | `model_3999.pt` (byte-identical to the one on the `legs-only-locked/version-6w5_2026-11-04_22-06-35` branch), `params/`, `code/` (the task code of that run), `CODE.md` |
| `02_legs_only_no_veering/` | `model_2999.pt`, `params/`, `code/` (+ `verify_cfg.py`), `CODE.md` |
| `VERSIONS.md` | the runs that led to v5lim and v6w5, and lessons learned |

## Retrain v5lim -> v6w5 (repo root, mjlab venv)
Each `code/` folder expects to sit two levels below the repo root:
```
cp -r slow_net/01_legs_only_mixed_terrain_joint_limits/code iterations/legs_v5lim
cp -r slow_net/02_legs_only_no_veering/code iterations/legs_v6w5
K5="LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15"
K6="$K5 LEGS_YAW_FIX=1 LEGS_W_YAWRATE=-0.5 LEGS_W_YAWHOLD=-1.5 LEGS_W_ABAD=-0.5 LEGS_X_MIN=3.0"
# 1. check that each tree rebuilds the run's config (reward terms, wheel armature, action scale, curriculum)
python iterations/legs_v6w5/verify_cfg.py iterations/legs_v5lim slow_net/01_legs_only_mixed_terrain_joint_limits/params/env.yaml legs_v5lim $K5
python iterations/legs_v6w5/verify_cfg.py iterations/legs_v6w5 slow_net/02_legs_only_no_veering/params/env.yaml legs_v6w5 $K6
# 2. train
env $K5 RUN_NAME=legs_v5lim MAX_ITER=4000 FOREGROUND=1 iterations/legs_v5lim/scripts/train_legs_only.sh
env $K6 WARM_START=<v5lim model_3999.pt> RUN_NAME=legs_v6w5 MAX_ITER=3000 FOREGROUND=1 iterations/legs_v6w5/scripts/train_legs_only.sh
```
The run names matter: `register.py` selects v6w5's command-relative yaw terms by run name.

**How exact:** both `code/` folders are reconstructed (the launcher did not save code at that version) and
config-checked by `verify_cfg.py`: 31 / 31 (v5lim) and 34 / 34 (v6w5) reward terms plus wheel armature, wheel action
scale and curriculum match; a wrong run name gives 2 mismatches. Function bodies and the launcher are not covered.
**Robot model:** both runs trained on the challenge's earlier `dhav1w.xml` (wheel inertia 0.0012 / 0.0022 kg m²,
before the 4 Nov update). This repo has the newer one (0.0007 / 0.0012), so a retrain here uses lighter wheels; every
stage from it10_sfw on trained on the newer model.
