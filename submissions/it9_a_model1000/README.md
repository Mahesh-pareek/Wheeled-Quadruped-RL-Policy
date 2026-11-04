# it9_a model_1000: legs_v5lim fine-tuned to go straight

- **Owner:** the author. Donor policy: teammate's `legs_v5lim` model_3999.
- **Base commit:** `50361b7`, plus the uncommitted `iterations/it9_straight/` (copied in `source/`).
- **policy.pt SHA256:** `0c21b5b5c8aab52cd498f71d8569e6f5d4d9f306409fb740cebac5717cafae3b`. This is the exact checkpoint evaluated, a plain rsl_rl actor-critic file (MLP 512-256-128, ELU, 360-d obs, 16-d action).
- **Training:** 1,000 iterations warm-started from the donor, 4096 envs, A100. It ran as HPC cluster debug-chain jobs 151208 → 151209 using `source/iterations/hpc/train_chunk.pbs`. The command, from the repo root:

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
- The donor's PPO settings.

Wheels stay braked: wheel action scale 0, as in the donor. The self-collision knobs (`XT_W_CLEARANCE`, `XT_W_SELFCOLL`, `XT_PUSH_XY`) were **off** for this run.

## Deploy contract

`deploy.yaml` is the training run's descriptor with one edit: `twist_command.lin_vel_x` is set to **[−0.5, 5.0]**. As evaluated it was [−6, 6]; that copy is in `evaluation/deploy_as_evaluated.yaml`.

- **5.0 m/s top speed:** at cmd 5.5 m/s and 0 kg the same-side wheels still graze, with 0.0 cm clearance. Safety passed, but there is no margin.
- **−0.5 m/s reverse:** the policy trained in reverse only to 0.5 m/s.

## Scorecard (quick battery, scorecard_version 3)

`evaluation/scorecard.json`; the donor's is in `evaluation/donor_scorecard_quick/`.

| | donor | it9_a model_1000 |
|---|---|---|
| Total | 0.00 (gate FAIL: 1 push self-collision) | **84.77 (gate PASS)** |
| Nominal 100 m time | 24.63 s | **22.08 s** |
| Nominal average speed | 4.06 m/s | **4.53 m/s** |
| Dash points, of 60 | 53.97 | 54.23 |
| Sim points, of 25 | 17.09 | 17.82 |
| Push pass rate | 0.75 | **1.00** |
| Falls | 1 | **0** |
| Yaw tracking quality | 0.26 | 0.20 |
| Command tracking | 0.72 | 0.65 |
| Signed CoT, 100 m | 0.21 | 0.24 |

## Backtester: vxmax (`evaluation/backtester/it9_a1000_vxmax`)

Full-stick standing-start dashes, 3.5–5.5 m/s × 0/2/5 kg, nominal, seed 42.

| | donor | it9_a model_1000 |
|---|---|---|
| Safety passes | 15/15 | **15/15** |
| Unpiloted 100 m finished | 0/15 (circles off course) | **15/15**, 22.5–26.7 s |
| Best 2 s sustained speed | 3.80–4.70 m/s | **4.55–5.09 m/s** |
| Mean yaw rate, zero-yaw command | +0.08 to +0.18 rad/s | **+0.01 to +0.04 rad/s** |
| Minimum same-side wheel clearance | 0.0 cm on 3/15 | 0.0 cm on 1/15 (cmd 5.5, 0 kg); 1.1–3.6 cm elsewhere |

## Known limitations

- **Weave.** Yaw-rate RMSE is 0.70–1.05 rad/s, against 0.35–0.57 for the donor. The heading holds on average, but the trunk zig-zags within strides. The scorecard's yaw-tracking quality is 0.20, against 0.26 for the donor.
- **Wheel clearance margin is small at full speed.** `it9_c`, which adds a clearance penalty, a 5× contact penalty and scorecard-sized pushes, is training to add margin.
- **CoT** is about 10% higher than the donor's.
- **Not run:** the full scorecard battery and the 36-case badterrain_hs suite. Slopes are out of scope; this policy family never trained on them.
