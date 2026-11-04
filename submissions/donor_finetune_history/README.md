# Fine-tuning the donor `legs_v5lim`: everything trained and what it achieved

- **Donor:** the teammate's `legs_v5lim` model_3999. It is a bounding leg gait with braked wheels (wheel action scale 0) that reaches 4–4.7 m/s, but it **circles**. With a zero yaw command it drifts +0.08 to +0.2 rad/s counter-clockwise, turning 400–1,000° in a full-stick dash. It never finishes 100 m unsteered.
- The work ran on 4–5 Nov 2026 on the HPC cluster (A100, 4096 envs) and the Mac (evaluation and CPU gates at 32 envs).

## Approach (it9_straight)

it7, the earlier attempt, moved the donor into a different env (unlocked wheels, other penalties) and the fleet fell over. it9 does the opposite:

- **Env:** the donor's own training env, rebuilt from the teammate's `legs_only` source (`source/iterations/it9_straight/donor_env/`, unchanged). Its dumped config matches the donor's `env.yaml` field for field.
- **PPO:** the donor's settings (lr 1e-3 adaptive, 5 epochs, 8 mini-batches, entropy 0.01).
- **Added on top:** only the targeted terms. Every knob is an env var and is off unless set; see `source/iterations/it9_straight/env_cfg.py`.

| Knob / term | Purpose |
|---|---|
| `heading_hold` −1.0, `yaw_rate_error` −0.5 (always on in it9) | Price heading drift and the stride-averaged yaw bias |
| Command mix: heading envs 0.5 → 0.2, straight zero-yaw envs 0.2 → 0.4 | More of the open-loop dash case |
| Mirror-symmetry loss 0.2 | Asymmetric hind-leg phasing (0.42 instead of 0.50 of a cycle) |
| `XT_SLOPES=1` | 15° pyramid slopes |
| `XT_W_CLEARANCE`, `XT_W_SELFCOLL`, `XT_PUSH_XY` | Self-collision fix: same-side wheel clearance, contact weight, push strength |
| `XT_HEADING_LONG=1`, plus `XT_W_HEADING` / `XT_W_YAW` | Heading reference that survives vx resamples |

CPU gates (`gates/`) ran before every GPU run:

- **Gate 0:** the config matches the donor's.
- **Gate S:** the new penalties track the real drift.
- **Gate C:** with the donor or warm-start policy in the training mix, falls do not rise.

## Runs

| Run | Start | Settings | Iterations | Outcome |
|---|---|---|---|---|
| `it9_smoke` (job 151199) | donor | it9 defaults | 300 | Bias +0.137 → −0.007 rad/s on the 10 worst-circling cases; weave up |
| **`it9_a`** (151208–151210) | donor | it9 defaults | 1,500 | **model_1000 is the submitted policy** (below) |
| `it9_b` (151250) | donor | + slopes | stopped at ~250 | **Collapsed** once envs reached steeper slope rows: trunk contacts 1.2 → 22, tracking 0.60 → 0.13. Slopes dropped from scope |
| `it9_c` (151291–151293) | it9_a model_1000 | + self-collision fix | 0 | Crashed at startup on a config bug (push override applied to the play cfg); fixed and folded into it9_d |
| `it9_d` (151412–151414) | it9_a model_1499 | + long heading reference, heading −3.0, yaw −1.5, clearance −2.0, self-collision −5.0, pushes ±1.1 m/s | in progress | model_300 evaluated (below) |

## Results

Backtester runs are nominal with seed 42; case seeds are a stable hash of the case id, so runs pair one-to-one. The scorecard is the quick battery, scorecard_version 3.

| | donor | it9_a model_500 | **it9_a model_1000** | it9_d model_300 |
|---|---|---|---|---|
| Quick scorecard total | 0.00 (gate FAIL) | 0.00 (gate FAIL) | **84.77 (PASS)** | 86.29 (PASS) |
| Scorecard falls / pushes passed | 1 / 3 of 4 | 2 / 2 of 4 | **0 / 4 of 4** | 2 (tracking tests) / 4 of 4 |
| Nominal 100 m (scorecard) | 24.63 s | 22.59 s | **22.08 s** | 23.71 s |
| vxmax safety | 15/15 | 14/15 | **15/15** | 15/15 |
| vxmax unsteered 100 m finishes | 0/15 | 14/15 | **15/15** | 15/15 |
| vxmax piloted 100 m, mean | 24.9 s | — | **22.2 s** | 24.1 s |
| Best 2 s speed, mean / max | 4.33 / 4.70 | — | **4.86 / 5.09** | 4.41 / 4.71 |
| Lateral offset at 100 m, mean | DNF (circles) | — | +36 m | **−7 m** |
| Heading change at 100 m, mean | 400–1,000° | — | +32° | **+7°** |
| badterrain_hs safety (36 cases) | 32/36 | — | **34/36** | not run |
| badterrain_hs mean \|yaw bias\| | 0.092 | — | 0.030 | not run |

Takeaways:

- **it9_a model_1000** is the best all-round policy and the submitted one. It is about 2.5 s faster than the donor over 100 m, passes the gate, has 0 falls, and finishes every dash unsteered. It still drifts 20–54 m sideways over 100 m.
- **The drift came from the heading penalty's reference resetting every 2.5 s** on vx resamples, so it never saw long-horizon drift. it9_d's long reference cuts the lateral offset from +36 m to −7 m.
- **At heading weight −3, that costs about 1.6–2 s of 100 m time**, two falls in the scorecard's low-speed tracking tests, and about 2× the training trunk contacts. A middle weight (−1.5 to −2) with the long reference is the next step.
- **Every self-collision seen is a same-side front/rear wheel clash** in the bound's gather phase. Wheel clearance improved from 0.0 cm (model_1000, one graze) to 1.8 cm (it9_d model_300).

## Contents

- `checkpoints/<run>_<model>/`: `policy.pt` plus `deploy.yaml`, `agent.yaml`, `env.yaml`, all exactly as evaluated (deploy bound [−6, 6]). SHA256 prefixes:
  - `it9_smoke_model_299`: `5757057d`
  - `it9_a_model_500`: `72b4d8e4`
  - `it9_a1000_model_1000`: `0c21b5b5`
  - `it9_d300_model_300`: `a7b834ac`
- `source/iterations/`: the it9 task, the donor env source, the helper modules it imports (it7 rewards, it3 symmetry, it1 runner), `train.py` and the HPC cluster job scripts. They go into the repo at the same paths, base commit `50361b7`. The full write-up is `source/iterations/it9_straight/README.md`.
- `gates/`: the CPU gate results for each run.
- `evaluation/backtester/`: summaries for the donor and each evaluated checkpoint: vxmax, badterrain_hs, and circling10 (the 10 cases where the donor turned most).
- `evaluation/scorecards/`: quick-battery `scorecard.json` and `runs.csv` per policy, including the donor.

Reproduce a run (from the repo root; knobs as in the table):

```bash
python iterations/train.py it9_straight --task xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1 \
  --warm_start <checkpoint.pt> --num_envs 4096 --max_iterations 1500 --seed 42 --headless
```
