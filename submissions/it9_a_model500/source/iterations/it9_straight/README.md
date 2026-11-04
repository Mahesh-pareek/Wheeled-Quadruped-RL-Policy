# it9: stop legs_v5lim from circling, in its own env

Donor: `legs_v5lim` model_3999 (`logs/warm/donor_v5lim_model_3999.pt`, copied from the teammate's run folder with its `params/`).

## The problem

`results/iter_eval/donor_v5lim_badterrain_hs`, 36 cases, every command with yaw rate 0:

| | donor_v5lim | baseline_v2 |
|---|---|---|
| Mean yaw-rate error (bias) | +0.054 rad/s, positive (CCW) in 31/36 cases | +0.056 rad/s |
| Mean \|yaw-rate error\| | 0.25–0.79 rad/s | 0.03–0.46 rad/s |
| Worst heading change | 186° (5 kg asymmetric payload), 175° (12° slope up), 165° (grass slope up) | 135° (sprint-stop-sprint) |

The drift is one-sided and steady, and worst where something pushes the robot sideways (asymmetric payload, slope, lateral push). The \|error\| is about 3× baseline's because the bound swings yaw within every stride.

## Why the donor's env allows it

From the donor's `params/env.yaml`:

- `track_ang_vel_z` is an exp kernel with weight 0.5 and std 0.1–0.25. A 0.1 rad/s bias still earns 85% of the term.
- `rel_heading_envs` is 0.5. Half the fleet receives a heading P-controller command, so during training the command steers the drift back. The backtester and the dash hold wz = 0 open loop.
- The terrain is only flat and random rough. There are no slopes, which is where the drift is worst.

## Why not it7, and why not the teammate's v6/v7

- **it7** moved the donor into it5's env: unlocked wheels, different penalties, payloads and pushes. In smoke run 151106 the fall rate reached 0.9998 by iteration 299, and the cap dropped from 4.5 to 3.2. The env shift made the donor fall before any anti-circling could act.
- **Teammate v6w5 / v7w5** (`legs_only/yaw_rewards.py`) add an instantaneous \|wz\| (or \|wz − cmd\|) penalty, a squared yaw rate and a hip-abduction mirror. Their `yaw_hold` moved only from −0.32 to −0.28 in about 1,100 iterations, because an instantaneous term mostly measures the within-stride wobble (~0.3 rad/s) that a bound cannot remove. The bias, which integrates into the circle, is a small share of it.

## What it9 changes

The env is the donor's own. `donor_env/` is the teammate's `legs_only` source, unchanged, run with the v5lim job's knobs (`LEGS_TERRAIN=mixed`, `LEGS_LIMIT_PEN=1`, −5 / −0.3 / −0.15). Gate 0 checks the dumped config against the donor's `env.yaml`: the only differences are run-time `num_envs` and seed. The PPO settings are the donor's `agent.yaml`; the shared `rl_cfg.py` has since moved to 3e-5 fixed.

On top of that:

| Change | Targets |
|---|---|
| `heading_hold` −1.0: \|integrated heading error\| since the last command change | The drift the pilot has to fight. A 0.1 rad/s bias builds up to 0.25 rad over a 2.5 s command |
| `yaw_rate_error` −0.5: \|stride-averaged wz − cmd\| (EMA τ 0.3 s), linear | The bias without the wobble; still has a gradient where the exp kernel is flat |
| Heading envs 0.5 → 0.2, straight forward envs 0.2 → 0.4 | More of the open-loop, zero-yaw case that the dash and the backtester actually run |
| Mirror loss 0.2 (it3) | The hind pair runs 0.42 of a cycle apart instead of 0.50, which an equivariant actor cannot hold |
| Speed cap starts at 4.5 m/s (`XT_SPEED_X_START`) | The donor finished at 5.0. A warm start would otherwise restart the cap at 1.0 |

All weights can be overridden with `XT_W_HEADING`, `XT_W_YAW`, `XT_REL_HEADING`, `XT_REL_FORWARD` and `XT_MIRROR_COEF`.

## Gates (`check_gates.py`, CPU, 32 envs)

- **S:** straight commands pinned on flat ground. The new penalties must grow with each env's \|bias\|, and the donor's mirror error is reported.
- **C:** the donor in the full it9 training mix against the donor in its own env. Terminations must match, and the new terms must stay a modest share of positive reward.

Results (4 Nov, donor model_3999), in `results/feasibility/it9_gates_{s,c}.json`:

- **S passed.** Survival was 32/32 at cmd 2.0 and 4.5, at 2.66 and 4.89 m/s. The CCW bias reproduces in mjlab (+0.058 / +0.078 rad/s). Per env, the penalty correlates with \|bias\| at r = 0.60–0.92. The donor's mirror error is 0.23–0.26 of \|a\|.
- **C passed.** Trunk-contact terminations are the same in both envs, 0.375 per env-minute. The new terms are 8.8% of positive reward, and the largest penalty is still `soft_landing`. Reward per step is 1.80 in the donor's env and 1.71 in it9's.

## Smoke run (job 151199, 300 iterations, debug queue)

- **Training:** the speed cap went 4.5 → 5.0 and the symmetry loss 0.94 → 0.20. There were no NaNs, and terminations stayed at the donor's level.
- **Eval:** `results/iter_eval/it9_smoke_circling10`, the 10 badterrain_hs cases where the donor turned most. Seeds are a stable hash of each case id, so the cases pair one-to-one with the donor's run.

| | donor | it9 smoke |
|---|---|---|
| Mean yaw bias | +0.137 rad/s | −0.007 rad/s |
| Heading change, 8 flat / disturbance cases | 44–186° | 9–46° |
| Lateral excursion, payload and push cases | 23–33 m | 3–20 m |
| Heading change, 2 slope-up cases | +165, +175° | −88, −108° (flipped) |
| Yaw RMSE at 3.5–5 m/s | 0.37–0.49 | 0.70–0.88 (more weave) |
| Safety | 10/10 | 10/10 |

The heading now holds on average, but partly through weaving. Slopes are unconstrained because the donor's env has none. `XT_SLOPES=1` adds 15° pyramid slopes in both directions, at 0.15 + 0.15 of the terrain mix, for a follow-up run if 1,500 iterations do not fix the slopes.

## Runs on the HPC cluster

| Run | Job | What | Status (4 Nov, 23:06) |
|---|---|---|---|
| `it9_a` | 151208 → 151209 → 151210, debug chain (`train_chunk.pbs`) | it9 defaults, 1,500 iterations, seeds 42/43/44 | chunk 1 at model_500; cap 5.0, symmetry loss 0.16, terminations flat |
| `it9_b` | 151250, standard_ext, 3 h 45 min | it9 + `XT_SLOPES=1`, 5,000 iterations, seed 7, warm start from the donor (a clean A/B against `it9_a`) | queued |

Gate C with slopes (`results/feasibility/it9_gates_c_slopes.json`): trunk contacts were 0.5 per env-minute, against 0.625 for the donor in its own env, and the new terms were 9.1% of positive reward. The terrain ladder starts at row 0, where the slopes are nearly flat, so the gate covers the start of training only.

## Run

```bash
python iterations/train.py it9_straight --task xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1 \
  --warm_start logs/warm/donor_v5lim_model_3999.pt --num_envs 4096 --max_iterations 1500 --headless
```

Accept a candidate only if the backtester on `badterrain_hs` and `vxmax` shows:

- the mean yaw bias is at least halved and the worst heading change is under 45°;
- there are no new safety failures;
- dash speed is within 5% of the donor's.
