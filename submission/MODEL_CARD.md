# Model card: it21_b model_1600, DHAV-Hy 100 m dash

A full-stick 100 m dash policy for the DHAV-Hy wheeled quadruped. It is **it21_b model_1600**, the last of seven PPO stages. The new step trains the wheels against **rolling resistance**: the backtester's ground has it, and every earlier stage trained without it. On the local backtester it runs the 100 m in **15.70–15.79 s at 0 kg and 17.53–17.60 s with 5 kg** (3 seeds, full stick 7.0 m/s). The calf stays within 1.12× its no-load speed throughout.

## Architecture

**Robot.** DHAV-Hy, 16 actuated DoF: per leg a hip-abduction, thigh and calf (knee) joint plus a driven wheel. Total mass is 22.9 kg. Motors follow the DC torque-speed curve in `xterra_loco/mjlab/assets/dhav1w/dhav1w_constants.py`:

| Joint | Stall torque | No-load speed |
|---|---|---|
| hip, thigh | 40 N·m | 19.03 rad/s |
| calf | 80 N·m (2:1) | 9.52 rad/s |
| wheel | 14 N·m | 45 rad/s, free spin 40 rad/s (3.44 m/s rim) |

**Policy network.** The actor is an rsl_rl MLP with layers 372 → 512 → 256 → 128 → 16 and ELU activation. The critic is the same shape over a privileged 416-d input: base velocity, height scan, contacts, contact forces and terrain history. Observation normalization is off. The action distribution is Gaussian with a scalar std capped at 0.9.

**Actor input** (term-major, oldest frame first, 6 frames = 0.12 s of history):

| Term | Width |
|---|---|
| velocity command | 3 |
| base angular velocity (×0.25) | 3 |
| projected gravity | 3 |
| joint positions relative to default | 16 |
| joint velocities (×0.05) | 16 |
| previous actions | 16 |
| pose command | 3 |
| heading feature | 2 |

That is 62 × 6 = 372 inputs. There is no base linear velocity, so speed must be inferred from proprioception.

**Action.** 16 dims, interleaved per leg (FL, FR, RL, RR; hip, thigh, calf, wheel). Leg joints take PD position targets (scale 0.125 for the hip, 0.25 for the thigh and calf; Kp 40, Kd 1). Wheels take velocity targets at 10 rad/s per unit. The policy runs at 50 Hz over a 200 Hz PD loop.

**Deployed module (`final.pt`).** The network above, wrapped in TorchScript:

- **Heading integrator** (`iterations/it10_heading/features.py`). It computes the 2-d heading feature inside the module, from the gyro yaw rate minus the commanded yaw rate: a leaky integral with τ 4 s and a low-pass with τ 0.5 s, gated on commanded speed. It keeps the feature's 6-frame history as module buffers. The deploy input therefore stays the standard 360-d contract.
- **Exact left/right mirror averaging:** a(x) = ½[π(x) + M π(M x)].
- **+12 integral gain**, added to the feature columns at export (`make_submission.py --add_gI 12`).

The policy is **stateful**. It must be called exactly once per 50 Hz step, in order, at batch size 1. This is declared under `policy_state` in `deploy.yaml`.

## How it was trained, from the start

Each stage is a PPO fine-tune (rsl-rl-lib 5.4.0) of the previous stage's checkpoint, unless stated otherwise. All stages use 4096 parallel envs in mjlab/MuJoCo-Warp, 0.005 s physics with decimation 4, procedural terrain (flat and random rough), a mirror-symmetry loss with coefficient 0.5, and PPO with 24 steps per env, 5 epochs, 8 minibatches, γ 0.99, λ 0.95, clip 0.2, adaptive-KL learning rate (target 0.01) and entropy 0.002.

| # | Stage → checkpoint | Started from | What it added, and why |
|---|---|---|---|
| 0 | donor `legs_v5lim` → model_3999 | an earlier team policy, trained in the donor env (`iterations/it9_straight/donor_env/`) | A legged bound/trot on the challenge's velocity task. It circled: a steady +0.05 rad/s yaw bias. |
| 1 | it9_e → model_1499 | stage 0 | Anti-circling in the donor's own env: heading-relative yaw terms with yaw commands held open loop (`iterations/it9_straight`). |
| 2 | it10_sfw → model_500 | stage 1 | The real wheel (armature 0.01 instead of a locked "round foot"); **wheel assist**, where the wheel actions get a velocity scale and start from zero output rows; the heading integrator feature; lower action noise (`iterations/it10_heading`). |
| 3 | it11_b → model_600 | stage 2, with a seeded PI prior | Speed gate on the heading feature, lateral self-collision terms, a command-relative progress cap, ±4 cm COM randomization and mirror loss 0.5. Submitted as PR #8. |
| 4 | it16_c → model_1500 | stage 3, also the anchor | **Sprint lane**: 30% of episodes hold full stick from standing for 20 s. An anchor loss toward the donor actor decays to 0 over 1500 iterations. Wheel pre-spin penalty, zero-command stance term, learning rate 1e-4, no calf constraint (`iterations/it16_sprint`, `it14_hwlimits`). PR #10. |
| 5 | it17_a → model_2400 | stage 4, also the anchor | **Removes a hidden speed ceiling.** Progress used to be paid only up to 6 m/s; now it is paid up to 7 m/s at full stick (`LEGS_X_CEIL`, `XT10_X_MAX` 7.0). Full stick (command ≥ 6 m/s) means "as fast as possible": x tracking is one-sided, and bounce terms are halved because flight is part of the gait. Below full stick, progress is capped at the command + 0.1. 90% of flat envs sprint, and pre-spin is off. The anchor floor is 0.2 after 1500 iterations (`iterations/it17_fastcap`). |
| 6 | it18_f → model_300 | stage 5, also the anchor (300 iterations, floor 0.2) | **Capped pre-spin**: the uncapped term asked a 3.44 m/s rim to match a ~7 m/s hub, which taxed every flight phase. It now prices only a rim slower than min(hub, 3.3 m/s) (`XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3`). **Launch bonus**: forward speed is rewarded during the first 1.5 s of full-stick episodes (`XT18_W_LAUNCH=0.5`). Trained with the it17 task. |
| 7 | **it21_b → model_1600** | stage 6, also the anchor (300 iterations, floor 0.2) | **Rolling resistance in training** (`XT20_ROLL=0.01:0.01`, `iterations/it20_cheetah/env_cfg.py`): wheel contacts are compiled with condim 6, torsional friction 0.02 and rolling friction 0.01 m, the backtester floor's values. Stage 6's recipe is otherwise unchanged. |

**Why stage 7.** Every earlier stage trained the wheel contacts with condim 3, which has no rolling resistance. The backtester's floor uses condim 6 with rolling friction 0.01 m. On a 0.086 m wheel that is a drag of about 12% of each wheel's load. Zeroing only that coefficient in the backtester sped stage 6 up from 16.08 to 14.71 s at 0 kg and from 18.65 to 15.28 s with 5 kg. The policy had never felt the drag it was scored under. Stage 7 recovers part of that gap: about −0.3 s at 0 kg and −1.0 s with 5 kg.

**Why model_1600.** Like every fine-tune in this chain, the run improves fast and then drifts. Its in-job evals, and a local 3-seed screen of later checkpoints, put the best point near iterations 1400–1600. model_2500 ran 15.88 / 17.81 s (seed 42) with the calf at 1.129×. model_1600 is the fastest checkpoint that stayed within 1.12× on every seed.

```
legs_v5lim 3999 --> it9_e 1499 --> it10_sfw 500 --> it11_b 600 --> it16_c 1500
  --> it17_a 2400 (progress ceiling 7 m/s) --> it18_f 300 (capped pre-spin, launch bonus)
  --> it21_b 1600 (rolling resistance) --make_submission --add_gI 12 --vx 7.0; strip_debug--> final.pt
input 360-d proprioception --> HeadingWrapper (+2 heading features) --> mirror-averaged MLP 372->512->256->128->16 --> 12 joint targets + 4 wheel speeds
```

## Training of the final stage

- **Task:** `xTerra-Mjlab-Velocity-Cheetah-Dhav1w-Phase1` (`iterations/it20_cheetah/register.py`). It is the it17 env plus the `XT20_*` knobs. With `XT20_CLOCK`, `XT20_W_*` and `XT21_HIST` unset, as here, the observations and rewards are exactly the it17/it18 ones.
- **Knobs:** the full set is in `scripts/hpc_iter/launch_it21.sh`, variant `b`: the shared `COMMON` string plus `XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01`. The learning rate is 1e-4. The warm start and the anchor are stage 6's model_300.
- **Run:** a chain of 22-minute jobs (`scripts/hpc_iter/chain_it21.sh`, `chunk_it21.pbs`). Each job resumes the newest checkpoint of the same run, so the iteration counter and the anchor schedule carry across jobs. model_1600 lies in the job folder `2026-11-06_05-04-41_it21_b_chain`.
- **Stack:** mjlab 1.5.3, MuJoCo 3.10.0, MuJoCo-Warp 3.10.0.3, Warp 1.15.0, rsl-rl-lib 5.4.0, PyTorch 2.13.0, Python 3.12.

## Evaluation

Local backtester, nominal mode, 100 m full-stick dash from standing on flat ground at command 7.0 m/s, default motor law. These are simulator proxies, not official scores.

| Policy | 0 kg (seeds 42/7/11) | 5 kg (seeds 42/7/11) | Worst calf / no-load |
|---|---|---|---|
| stage 6, it18_f model_300 (seeds 42/7 only) | 16.07 / 16.04 s | 18.74 / 18.52 s | 1.118 |
| **this policy, it21_b model_1600** | **15.79 / 15.70 / 15.73 s** | **17.60 / 17.53 / 17.58 s** | **1.111** |

- All six dashes passed the safety gate: no fall, no self-collision, pitch and roll within 70°.
- **Coast motor law** (`--overspeed-torque coast`, seed 42): 15.84 s and 17.30 s, both safe. The calf reaches 1.49× and 1.59× no-load, and the knee goes 0.10–0.11 rad past its stop. Every policy in this chain does this under coast.
- **The 5 kg dash is chaotic.** A 1e-6 change in the actions moved one 5 kg finish by 0.3 s. Differences under about 0.3 s from single 5 kg runs are noise.
- **Not run for this card:** the full scorecard, the terrain holdouts and hardware tests. The PR evaluation adds the scorecard and the holdouts.

## Interfaces

- `deploy.yaml` is the run's `params/deploy.yaml`, changed only through export. `heading_feat` moves inside `final.pt`, so the per-frame observation goes from 62 to 60. vx narrows from ±7.0 to [−0.5, 7.0]. `policy_state` is added.
- Deploy velocity limits: vx [−0.5, 7.0] m/s, vy ±0.5, ω_z ±1.0. Full stick, 7.0 m/s, is the trained "as fast as possible" regime.
- `agent.yaml` is byte-identical to the run's `params/agent.yaml`.

## Artifacts

| File | What | SHA-256 |
|---|---|---|
| `final.pt` | TorchScript policy, stateful, debug members removed | `1170d173d0bd56c668c2bdc5f6fe6962245f6b652597d4bd217373659d1caf85` |
| `final_weights.pt` | model_1600 with +12 gI, optimizer state removed | `c6581b49772c1c723547e7e428f41bcd5def66f618ec3459a332a30e621611a2` |
| `deploy.yaml` | deploy contract | `a6264b8d7ef1910ab3c2e0c656e3e61f46ea32c17280e8e2de049da2b13a7a8a` |
| `agent.yaml` | runner config, identical to the run's | `dac652caf1979255d0f15586f1d5ff29cadc4321f1bfbcdcdd990ff8a529bec0` |
| stage 7 run `model_1600.pt` | raw checkpoint, `iterations/it20_cheetah/runs/2026-11-06_05-04-41_it21_b/` | `65dacb71e9fc8e545dc990fde44c4616286aaabf7df16522f0a51dfbc9cb948b` |
| stage 6 `model_300.pt` | `iterations/it17_fastcap/runs/2026-11-06_01-51-26_it18_f/` | `c4aecc9be27447cfcfde4f1d5711b9a905f9c49fb135e4b88b107e18a87bba7e` |
| stage 5 `model_2400.pt` | `iterations/it17_fastcap/runs/2026-11-06_00-44-12_it17_a/` | `00a88540501799f5e3426dbee65d9f535254e732e0f5966f29a19bf057ea06f1` |
| stage 4 `model_1500.pt` | `iterations/it16_sprint/runs/2026-11-05_19-34-47_it16_c/` | `c5dcfbd32f0cbd4359c4fc2e844fc036b1b77a5cc2abb56dd89b404258ece216` |

`final.pt` gives identical actions to the evaluated package over 1024 stateful steps (max abs diff 0.0). Stages 0–3's checkpoints are under `iterations/it10_heading/{warm,runs}/`, as in PR #8.

## Reproduce stage 7

The launch scripts read their warm starts from `logs/warm/`. Copy the run checkpoints there first:

| `logs/warm/` file | Copy of |
|---|---|
| `it16_c_model_1500.pt` | stage 4 run checkpoint |
| `it17_a_model_2400.pt` | stage 5 run checkpoint |
| `it18_f_model_300.pt` | stage 6 run checkpoint |

```bash
env <COMMON + variant b knobs from scripts/hpc_iter/launch_it21.sh> \
python -u iterations/train.py it20_cheetah --task xTerra-Mjlab-Velocity-Cheetah-Dhav1w-Phase1 \
  --num_envs 4096 --device cuda:0 --max_iterations 1600 \
  --experiment_name mjlab/dhav1w/it20_cheetah --run_name it21_b \
  --warm_start logs/warm/it18_f_model_300.pt --logger tensorboard --headless
python iterations/it10_heading/make_submission.py <run>/model_1600.pt <run>/params it21_b --add_gI 12 --vx 7.0
python iterations/it10_heading/strip_debug.py submissions/final/it21_b/policy.pt submission/final.pt
```

Stages 5 and 6 are reproduced the same way, with `launch_it17.sh` (variant a) and `launch_it18.sh` (variant f) and the `it17_fastcap` task `xTerra-Mjlab-Velocity-FastCap-Dhav1w-Phase1`.

## Known limitations

- **Calf margin is thin.** The worst seed reaches 1.111× no-load against the 1.12× limit. Under the coast motor law, the calf goes well over (1.49–1.59×).
- **The rolling-resistance value is the backtester's.** The organizers' contact model is unknown. A policy trained with rolling friction randomized over [0.0005, 0.012] (it21_a) was as fast but crossed 1.12× with 5 kg on two of three seeds, so this version uses the fixed value.
- **Fine-tune drift.** Later checkpoints of this run are slower. Do not substitute them without an eval.
- **Gait.** A flying trot: one wheel down at a time, duty about 0.13, about 3.45 Hz, about 2 m strides. Analysis puts ~75% of motor work into swinging the legs, so speed is power-limited. Experiments with forced bounds and gait clocks did not beat it, and are not part of this policy.
- **The stateful contract** still needs confirming with the organizers.
- **Not tested:** slopes and terrain holdouts for this checkpoint, latency beyond one tick, and real hardware.

## Provenance

Code and config are in this repository (`iterations/`, `scripts/hpc_iter/`). Compared with this `main`, the training code also changes `xterra_loco/deploy/mjlab_writer.py`, which writes the curriculum's final velocity ceiling into `params/deploy.yaml`, and `scripts/mjlab/train.py`, which skips EGL on macOS. The training fork's task package also registered an unrelated baseline task, which is omitted here. Robot description (MJCF/STL/URDF): xTerra Robotics.
