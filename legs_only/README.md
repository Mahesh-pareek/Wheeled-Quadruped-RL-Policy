# legs_only: stage 0 of the slow net's lineage (v6w5)

The mjlab task that trained **v6w5**, the starting checkpoint of the 7-stage chain behind it21b and spike600:
v6w5 -> it10_sfw -> it11_b -> it16_c -> it17_a -> it18_f -> it21_b (= it21b) -> spike600.

Stage 0 learns a pure leg gait with the wheels held at zero velocity (wheel armature 20, `wheel_lock.py`), with an
adaptive forward-speed command (`acs_command.py`, `speed_curriculum.py`) and yaw / abduction-mirror terms
(`yaw_rewards.py`). Task id `xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0` (`register.py`).

| path | what |
|---|---|
| `register.py`, `train.py`, `play.py` | task registration, trainer entry point, viewer |
| `acs_command.py`, `speed_curriculum.py`, `yaw_rewards.py`, `wheel_lock.py`, `stage2_rewards.py` | command sampler, speed ceiling, yaw terms, locked-wheel shim, stage-2 terms (not used by v6w5) |
| `scripts/train_legs_only.sh` | crash-tolerant launcher (resumes from the newest intact checkpoint, saves a code snapshot per run) |
| `scripts/eval_full.sh`, `scripts/grade.sh`, `scripts/calib_rewards.py`, `eval_strip.py` | evaluation helpers |
| `VERSIONS.md` | every legs-only run, its knobs and what was measured |
| `docs/speed_limit/` | the speed-limit / toppling note and its checks |
| `checkpoints/v6w5_model_2999.pt`, `checkpoints/v6w5_params/` | the v6w5 checkpoint the chain starts from, with its env / agent / deploy params |
| `checkpoints/v5lim_model_3999.pt`, `checkpoints/v5lim_params/` | v6w5's donor (warm start): v5lim, trained from scratch, final checkpoint; byte-identical to PR #11's `iterations/legs_v5lim/run/model_3999.pt` |

## Retrain v6w5 (repo root, mjlab venv)
```
LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15 \
LEGS_YAW_FIX=1 LEGS_W_YAWRATE=-0.5 LEGS_W_YAWHOLD=-1.5 LEGS_W_ABAD=-0.5 \
LEGS_X_MIN=3.0 WARM_START=legs_only/checkpoints/v5lim_model_3999.pt RUN_NAME=legs_v6w5 MAX_ITER=3000 \
FOREGROUND=1 legs_only/scripts/train_legs_only.sh
```
The run name must be `legs_v6w5`: `register.py` selects the command-relative yaw terms by run name (`_YAW_REL_RUNS`).
The donor v5lim was itself trained from scratch (stage 1, wheels locked, mixed terrain), 4000 iterations:
```
LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15 \
RUN_NAME=legs_v5lim MAX_ITER=4000 FOREGROUND=1 legs_only/scripts/train_legs_only.sh
```
So the full slow-net lineage is v5lim (scratch) -> v6w5 -> it10_sfw -> ... -> it21_b -> spike600 -> spikepush600.
Every earlier legs-only run is listed in `VERSIONS.md`.
Then the chain: `cp legs_only/checkpoints/v6w5_model_2999.pt logs/warm/v6w5_model_2999.pt` and run the
`scripts/chain/chain_stage.sh` stages in order (recipes in its header).
