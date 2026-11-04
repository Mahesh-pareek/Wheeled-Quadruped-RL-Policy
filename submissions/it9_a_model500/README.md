# it9_a model_500: legs_v5lim fine-tuned to go straight

- **Owner:** the author. Donor policy: teammate's `legs_v5lim` model_3999.
- **Base commit:** `50361b7`, plus the uncommitted `iterations/it9_straight/` (copied in `source/`).
- **policy.pt SHA256:** `72b4d8e4b879a455a2b418e38651e9afbe30e781170dcace72cf00db5716d92c`. This is the exact checkpoint evaluated, a plain rsl_rl actor-critic file (MLP 512-256-128, ELU, 360-d obs, 16-d action).
- **Training:** 500 iterations warm-started from the donor, 4096 envs, A100 (HPC cluster job 151208). The command, from the repo root, is below. On HPC cluster it runs through `source/iterations/hpc/train_chunk.pbs`.

  ```bash
  python iterations/train.py it9_straight --task xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1 \
    --warm_start <legs_v5lim/model_3999.pt> --num_envs 4096 --max_iterations 1500 --seed 42 --headless
  ```

## What changed vs the donor

The env is the donor's own training env. `source/iterations/it9_straight/donor_env/` is the teammate's `legs_only` source, unchanged, run with the v5lim knobs; the dumped config matches the donor's `env.yaml`. On top of that:

- `heading_hold` −1.0: the integrated heading error since the last command change.
- `yaw_rate_error` −0.5: stride-averaged \|wz − cmd\|.
- Command mix: heading-controlled envs 0.5 → 0.2, straight zero-yaw envs 0.2 → 0.4.
- A 0.2 mirror-symmetry loss on the actor.
- The donor's PPO settings (lr 1e-3, adaptive).

Wheels stay braked: wheel action scale 0, as in the donor. See `source/iterations/it9_straight/README.md`.

## Deploy contract

`deploy.yaml` is the training run's descriptor with one edit: `twist_command.lin_vel_x` is set to **[−0.5, 5.0]**. As evaluated it was [−6, 6]; that copy is in `evaluation/deploy_as_evaluated.yaml`.

- **5.0 m/s top speed:** the fastest full-stick command with zero safety failures at 0, 2 and 5 kg. At 5.5 m/s and 0 kg there was one self-collision.
- **−0.5 m/s reverse:** the policy trained in reverse only to 0.5 m/s.

## Evaluation (backtester, nominal, seed 42; paired against the donor's runs)

`evaluation/backtester/it9_a500_vxmax`: full-stick standing-start dashes, 3.5–5.5 m/s × 0/2/5 kg.

| | donor | it9_a model_500 |
|---|---|---|
| Unpiloted 100 m finished | 0/15 (circles off course) | 14/15, 22.1–24.8 s |
| Best 2 s sustained speed | 3.80–4.70 m/s | 4.31–4.97 m/s |
| Mean yaw rate, zero-yaw command | +0.08 to +0.18 rad/s | −0.02 to +0.03 rad/s |
| Safety passes | 15/15 | 14/15 (self-collision at cmd 5.5 m/s, 0 kg); 12/12 at cmd ≤ 5.0 |
| Positive-work CoT | 0.47–0.62 | 0.54–0.67 |

`evaluation/backtester/it9_a500_circling10` contains the 10 badterrain_hs cases where the donor turned most:

| | donor | it9_a model_500 |
|---|---|---|
| Heading change, 8 flat/payload/push cases | 44–186° | 1–24° |
| Lateral excursion | 8–33 m | 0.4–12 m |
| Safety passes | 10/10 | 10/10 |

## Scorecard (quick battery, scorecard_version 3; `evaluation/scorecard.json`, donor in `evaluation/donor_scorecard_quick/`)

| | donor | it9_a model_500 |
|---|---|---|
| Total | 0.00 (gate FAIL) | 0.00 (gate FAIL) |
| Nominal 100 m time | 24.63 s | **22.59 s** |
| Nominal average speed | 4.06 m/s | **4.43 m/s** |
| Dash points, of 60 | 53.97 | 54.14 |
| Sim points, of 25 | 17.09 | 15.12 |
| Push pass rate | 0.75 (right push self-collides) | 0.50 (left and front pushes self-collide) |
| Command tracking | 0.72 | 0.66 |
| Signed CoT, 100 m | 0.21 | 0.24 |

Both policies fail the gate on self-collision under a full push while cruising at 5.0 m/s. The scorecard's operating command comes from its own ladder, not from deploy.yaml.

## Known limitations

- **Push self-collision at 5 m/s.** Two of the four full pushes collide, against one for the donor. This is the next training target.

- **Weave.** Yaw-rate RMSE at speed is about 2× the donor's (0.8–1.1 against 0.35–0.57 rad/s). The heading holds on average, but the trunk zig-zags within strides.
- **Slopes.** On 12° slope-up cases it still turns about 80–120°, now in either direction. The donor's training env has no slopes. Run `it9_b` (same recipe plus 15° slopes, 5,000 iterations) is queued on the HPC cluster.
- **CoT** is 5–15% higher than the donor's.
- The full 36-case badterrain_hs suite was not run on this checkpoint (time). The scorecard is the quick battery only.
- 500 of a planned 1,500 iterations. Later checkpoints of `it9_a` are still training.
