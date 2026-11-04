# it9_a model_1000: training

`policy.pt` (SHA256 `0c21b5b5…ae3b`) is the teammate's `legs_v5lim` model_3999, fine-tuned for 1,000 PPO iterations so that it runs straight. It trained with 4096 envs on one A100 (HPC cluster).

## Files

- `iterations/train.py`: the launcher. It registers the folder's task, then runs the repo's `scripts/mjlab/train.py`.
- `iterations/it9_straight/`: the it9 task.
  - `env_cfg.py`: the donor env plus the anti-circling terms.
  - `rl.py`: the donor's PPO settings plus the mirror loss.
  - `register.py`: the task id, `xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1`.
  - `rewards.py`: the wheel-clearance term. It was off for this run.
  - `check_gates.py`: the CPU gates run before training.
  - `README.md`: the full write-up and results.
- `iterations/it9_straight/donor_env/`: the teammate's `legs_only` env source, unchanged, used to rebuild the donor's exact training env.
- `iterations/it7_legs_robust/rewards.py`: `heading_hold`, `yaw_rate_error` and the stride-averaged yaw.
- `iterations/it3_symmetry_yaw/`: the mirror map and the `SymmetricPpoCfg` PPO config.
- `iterations/it1_leg_unlock/rl.py`: `GuardedRunner`, the NaN guard and deploy.yaml refresh.
- `iterations/hpc/`:
  - `train_chunk.pbs`: the debug-queue chain job that resumes from the newest checkpoint. This run used it.
  - `train.pbs`: a single-job alternative.
  - `run_container.sh`: the container wrapper.

These files go into the repository at the same paths, at base commit `50361b7`. They need the repo's `xterra_loco` package and `scripts/mjlab/train.py`.

## Changes vs the donor

The env is the donor's own; its config matches the donor's `env.yaml` field for field. On top of it:

| Change | Value |
|---|---|
| `heading_hold`: integrated heading error since the last command change | −1.0 |
| `yaw_rate_error`: \|stride-averaged wz − cmd\| | −0.5 |
| Heading-controlled / straight zero-yaw command envs | 0.5 / 0.2 → 0.2 / 0.4 |
| Actor mirror-symmetry loss | 0.2 |
| PPO | donor's: lr 1e-3 adaptive, 5 epochs, 8 mini-batches, entropy 0.01 |
| Speed curriculum start | 4.5 m/s |

## Reproduce

```bash
python iterations/train.py it9_straight --task xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1 \
  --warm_start <legs_v5lim/model_3999.pt> --num_envs 4096 --max_iterations 1500 \
  --seed 42 --logger tensorboard --headless
```

The checkpoint is `model_1000.pt`. On HPC cluster it ran as two 23-minute debug-queue chunks of `train_chunk.pbs`, seeds 42 and 43, with chunk 2 resuming from model_500.

Optional knobs, all off for this run: `XT_W_CLEARANCE`, `XT_W_SELFCOLL`, `XT_PUSH_XY` (the self-collision fix, run `it9_c`) and `XT_SLOPES`.

## Results

- **Quick scorecard:** 84.77, safety gate passed. The donor scores 0 because it fails the gate.
- **Nominal 100 m:** 22.08 s, against 24.63 s for the donor.
- **badterrain_hs (36 cases):** 0 falls, 34/36 safety passes (donor 32/36), and mean drift down 67%.
