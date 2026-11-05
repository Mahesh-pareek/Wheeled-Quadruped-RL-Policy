# it9: stop legs_v5lim from circling, in its own env

Donor: `legs_v5lim` model_3999 (`logs/warm/legs_v5lim_model_3999.pt`, copied from the teammate's run folder with its `params/`).

## The problem

`results/iter_eval/legs_v5lim_badterrain_hs`, 36 cases, every command with yaw rate 0:

| | donor v5lim | baseline_v2 |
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

## Cluster runs

| Run | Job | What | Status (4 Nov, 23:06) |
|---|---|---|---|
| `it9_a` | 151208 → 151209 → 151210, debug chain (`train_chunk.pbs`) | it9 defaults, 1,500 iterations, seeds 42/43/44 | chunk 1 at model_500; cap 5.0, symmetry loss 0.16, terminations flat |
| `it9_b` | 151250, standard_ext, 3 h 45 min | it9 + `XT_SLOPES=1`, 5,000 iterations, seed 7, warm start from the donor (a clean A/B against `it9_a`) | **stopped at iteration ~250: collapsed** (see below) |
| `it9_c` | 151291 → 151292 → 151293, debug chain | it9 + self-collision fix (`XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1`), 1,500 iterations, warm start from `it9_a` model_1000 | queued |

Gate C with slopes (`results/feasibility/it9_gates_c_slopes.json`): trunk contacts were 0.5 per env-minute, against 0.625 for the donor in its own env, and the new terms were 9.1% of positive reward. The terrain ladder starts at row 0, where the slopes are nearly flat, so the gate covers the start of training only.

## Run

```bash
python iterations/train.py it9_straight --task xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1 \
  --warm_start logs/warm/legs_v5lim_model_3999.pt --num_envs 4096 --max_iterations 1500 --headless
```

Accept a candidate only if the backtester on `badterrain_hs` and `vxmax` shows:

- the mean yaw bias is at least halved and the worst heading change is under 45°;
- there are no new safety failures;
- dash speed is within 5% of the donor's.

## it9_b: slopes collapsed the fleet

It was healthy until the terrain curriculum moved envs onto steeper slope rows, then:

| Iteration | 100 | 150 | 200 | 246 |
|---|---|---|---|---|
| Trunk-contact terminations | 1.2 | 2.0 | 7.7 | 22.2 |
| Time-outs | 4.7 | 5.2 | 2.9 | 1.2 |
| `track_lin_vel_x` | 0.60 | 0.51 | 0.34 | 0.13 |

`it9_a` held at a higher mean terrain level (5.2, trunk contacts 1.6), so the slopes are the cause. Gate C missed this because every env starts on terrain row 0, where the slopes are nearly flat. Lesson: when a gate checks new terrain, pin envs to the top rows. Slopes are now out of scope; the target is a fast, straight 100 m dash with no collisions or falls.

## Self-collisions: diagnosis and it9_c

Every self-collision in the backtester's vxmax and badterrain_hs runs, for both the donor and it9_a, is a **front wheel hitting the rear wheel on the same side** (FR/RR or FL/RL), up to 283 N. The thigh-on-trunk contacts appear only on stairs.

Minimum same-side wheel clearance over the 15 vxmax dashes was **0.0 cm on 3 of 15 for the donor and 5 of 15 for it9_a model_500**. baseline_v2, which rolls, never comes within 1.3 cm of anything. The bound's gather phase brings the same-side wheels together under the trunk, and it9's longer, faster stride does this more often.

The donor env prices only actual contact (`undesired_contacts` at 1 N, weight −1, about 0.02 per contact step), which a faster stride outbids. It gives no gradient before contact. The scorecard's push (250 N for 0.1 s, about 1.1 m/s) is about twice the donor env's push range (±0.6 m/s), and its left and front pushes at 5 m/s collide.

it9_c knobs, all off by default:

- `wheel_clearance` (`rewards.py`), `XT_W_CLEARANCE=-2.0`: the sum over sides of ((0.05 − gap) / 0.05)², where gap = \|p_front − p_rear\| − 2 × 0.086 m.
- `XT_W_SELFCOLL=-5.0`: contact penalty per pair (donor: −1).
- `XT_PUSH_XY=1.1`: training push range in x and y (donor: ±0.6).

Gates, on the it9_a model_500 policy:

- **S** (`results/feasibility/it9c_gate_s_it9a500.json`): `wheel_clearance` costs −0.23 / −0.25 per step at cmd 4.5 / 5.0. The wheels run close constantly, and the term is about 7% of positive reward.
- **C** (`results/feasibility/it9c_gate_c.json`): trunk contacts 0.125 per env-minute in both the donor env and the it9_c env, with the ±1.1 m/s pushes on. The new terms are 8.7% of positive reward.

## it9_d: why the long heading term cost speed, and the fix (5 Nov)

it9_d model_300 (heading −3 with `XT_HEADING_LONG=1`) cut the dash's lateral offset from +36 m to −7 m, but lost 1.6 s on the 100 m, scored yaw quality 0.61 and tracking 0.47, and fell twice in the scorecard tracking tests (`track_-1_0_0`: tilt; `track_0_0_1`: self-collision while turning in place). The first `heading_hold_long` had three flaws:

1. **Clamped and never forgets.** After a push or a turn the error reached `max_err` = 1 rad, and the robot then paid the full −3 every step with zero gradient until a vy or wz change. That is a large, unlearnable penalty, and it pushes the policy toward caution.
2. **It taxed turning.** The reference integrated cmd wz, so any turn-tracking lag accumulated as heading error on top of `yaw_rate_error`.
3. **It charged drift while the robot was not moving.** The reference kept running while standing or turning in place, and that drift was charged once the robot moved again.

Fix (`rewards.heading_hold_long`):

- The term is active only on straight, moving commands (|wz| < 0.05). Otherwise the reference follows the actual yaw.
- The reference leaks toward the heading with τ = 8 s (`XT_HEADING_TAU`). A bias b settles at an error of b·τ, so 0.03 rad/s gives 0.24 rad, and a push kick decays.
- The clamp is now `max_err·tanh(|err|/max_err)`, which keeps a gradient.

A unit check with a fake env confirms all three: a 0.03 rad/s bias settles near 0.23, a 1.5 rad kick decays to 0.05 over 28 s, and turning in place costs 0. The next run should use the fixed term at a middle weight: `XT_HEADING_LONG=1 XT_W_HEADING=-1.5 XT_W_YAW=-1.0`, with the it9_c self-collision knobs.

**Physics update:** training must use the challenge's 4 Nov 22:40 assets (platipusperry13/xterra-central 7b83d29): lower wheel inertia in `dhav1w.xml`, and URDF masses and inertias updated to total 22.914 kg. They are now copied in. Every checkpoint before this date trained on the old wheel inertia. Submissions must also be TorchScript, built with `scripts/export_final.py`.
