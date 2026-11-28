# stride-cpg-idh/version-1 (this branch)

stride-cpg/version-1's CPG sprint actor (PR #29), retrained from the same S0 base with an **Intrinsic Dynamics Head**
(an auxiliary loss that predicts the applied joint torques). The method, lineage and limitations are in
`submission/MODEL_CARD.md`. This section shows how to reproduce everything and the full evaluation. The organisers'
starter README follows below, unchanged.

## What is in the branch

| path | what |
|---|---|
| `iterations/stride_cpg/` | CPG env, rewards, curriculum, runner, `idh.py` (IDH variant), `deploy.py` (TorchScript wrapper) |
| `iterations/stride_rmaid/`, `iterations/stride_control/` | the IDH head / torque capture (reused unchanged) and the Stride base it builds on |
| `scripts/stride_cpg/` | `train.py`, `stages.sh` (stage `sprint_idh`), `job.pbs`, `launch.sh`, `verify_idh.py`, `verify_contract.py`, `strip_debug.py` |
| `runs/stride-cpg-idh_v1/` | every run in the chain: S0 model_200 → S0 model_2999 → sprint_idh model_1999, each with `params/`, `experiment.json`, `source_snapshot/` |
| `submission/` | `final.pt`, `final_weights.pt`, `deploy.yaml`, `agent.yaml`, `MODEL_CARD.md` |
| `scoring/` | the team scoring platform used for the evaluation below (scenarios, gates, monitor, web viewer) |
| `docs/stride-cpg-idh_v1/evaluation/` | per-scenario `score.json` + `metrics.json` for this policy and stride-cpg v1, both motor models, plus the command-sweep CSVs |

The training code is exactly what ran on the cluster, with two exceptions:
- `deploy.py`, `verify_contract.py` and `strip_debug.py` are the later packaging versions from PR #29's check-1
  fix. `deploy.py` is a backward-compatible superset, and training does not import it.
- The cluster project name was removed from `launch.sh`, which now requires `XT_PBS_PROJECT`.

One field of the run record was blanked: `XT_BUNDLE`, the bundle path, in the sprint_idh `experiment.json`.

## Reproduce

**1. Verify the submission against the runs** (laptop, CPU, about a minute):

```bash
python scripts/stride_cpg/verify_idh.py
```

It checks:
- the lineage (warm-start sha256 and resume chain);
- `final_weights.pt` is byte-identical to `model_1999.pt`;
- a fresh export of the checkpoint acts exactly like `final.pt` (max difference 0.0 over 1000 stateful steps);
- `deploy.yaml` / `agent.yaml` (PR check 1).

**2. Rebuild `final.pt` from the checkpoint:**

```bash
python -m iterations.stride_cpg.deploy runs/stride-cpg-idh_v1/2026-11-27_21-48-06_sprint_idh/model_1999.pt out/ \
    --gait free --run-params runs/stride-cpg-idh_v1/2026-11-27_21-48-06_sprint_idh/params
python scripts/stride_cpg/strip_debug.py out/final.pt submission/final.pt     # removes debug members, same actions
```

**3. Retrain** (PBS cluster with the team's container bundle; 1 GPU, 2048 envs, 2000 iterations, seed 42):

```bash
export XT_PBS_PROJECT=<your project code>
bash scripts/stride_cpg/launch.sh child-smoke sprint_idh <path to a stride-cpg iteration with an s0_base run>   # debug queue
bash scripts/stride_cpg/launch.sh child       sprint_idh <same path>
```

`child` copies the parent's newest `s0_base` checkpoint into `./warm/` and logs its sha256. Here that is S0
model_2999, `597b33e57f27936f…`. The job then trains stage `sprint_idh`, which is `sprint` with `XT_VARIANT=IDH`.
To rebuild S0 itself:
```bash
bash scripts/stride_cpg/launch.sh s0
bash scripts/stride_cpg/launch.sh resume 2026-11-27_03-35-56_s0_base model_200.pt 200
```
That is S0 from scratch, then the resume that produced model_2999. The original S0 job stopped after model_200.
`resume` also queues PR #29's five S1 actors after it; they are not needed for this policy, so `qdel` them. Only
seed 42 was run, so a retrain matches in distribution, not bit for bit.

**4. Evaluate** (laptop; needs the DriveLab checkout from PR #19 / #34; about 10-15 min per motor model):

```bash
export MUJOCO_GL=glfw                       # Windows / macOS; the organisers' driver otherwise picks egl
python -m scoring.evaluate --policy submission/final.pt --label stride-cpg-idh-v1 --suite ensemble --motor both \
    --drivelab <DriveLab>/drivelab --repo <DriveLab>
python -m scoring.compare_table --motor dc stride-cpg-idh-v1 stride-cpg-v1
python -m scoring.server --drivelab <DriveLab>/drivelab --repo <DriveLab>   # web viewer, http://127.0.0.1:8780
```

**5. Command-sweep video.** This uses PR #33's `scripts/mjlab/generate_video_clips.py`, which is not in this branch:
check it out from branch `tools/sweep-video`.

```bash
python scripts/mjlab/generate_video_clips.py submission/final.pt submission/deploy.yaml videos/ --label stride-cpg-idh-v1 \
    --vx-max 7 --vy-values 0,0.25,0.5 --yaw-values 0,0.5,1.0 --duration 10 --jobs 2 --repo <DriveLab>
```

## Evaluation (28 Nov 2026)

Setup: DriveLab with the organisers' evaluator physics, 0.5 ms substeps. One run per scenario.

Each scenario is checked against **8 gates**. A scenario passes only if every gate that applies to it passes:

| # | gate | fails when |
|---|---|---|
| 1 | no fall | tilt ≥ 70° |
| 2 | no self-collision | any contact between two parts of the robot |
| 3 | no hard-stop impact | a leg joint hits its end stop faster than 1 rad/s |
| 4 | real-motor torque | more than 2 % of substeps above the measured o40 curve |
| 5 | straight line | drift > 10 m per 100 m (dashes only) |
| 6 | finishes | 100 m takes more than 40 s (dashes only) |
| 7 | sideways tracking | sideways-speed error > 0.15 m/s RMS |
| 8 | yaw tracking | yaw-rate error > 0.2 rad/s RMS when spinning in place |

The score (0–100) weights speed 3, stability 2.5, motors 2.5, safety 1.5, control 1 and energy 0.5. A scenario that
fails a gate has its score halved. All thresholds are in `scoring/weights.json`.

### Summary

| policy | evaluator motor: score, scenarios passed | measured o40 motor: score, scenarios passed |
|---|---|---|
| **stride-cpg-idh v1** (this branch) | 42.6, 1 / 14 | 41.9, 1 / 14 |
| stride-cpg v1 (PR #29) | 53.4, 5 / 14 | 42.3, 1 / 14 |

Category scores (evaluator motor), IDH against stride-cpg v1:

| | speed | stability | motors | safety | control | energy |
|---|---|---|---|---|---|---|
| IDH | 46.3 | 79.6 | 88.1 | 75.7 | 62.8 | 76.5 |
| stride-cpg v1 | 50.3 | 78.4 | 87.7 | 87.2 | 60.5 | 76.0 |

### Per scenario, evaluator motor

"end stop 10.1" means a leg joint hit its end stop at 10.1 rad/s (gate 3).

| scenario | stride-cpg-idh v1 | stride-cpg v1 |
|---|---|---|
| 100 m flat, ideal | 18.9 s, drift 14.7 m, end stop 10.1 — **fail** | 18.0 s, drift 4.9 m — pass |
| 100 m flat, realistic sensing | 19.3 s, drift 23.2 m, end stop 10.6 — **fail** | 18.1 s, drift 9.6 m — pass |
| 100 m with 250 N push | 18.8 s, drift 7.0 m, end stop 10.9 — **fail** | 18.1 s, drift 8.9 m, end stop 11.0 — **fail** |
| 100 m grass field | 29.2 s, end stop 10.8 — **fail** | 28.8 s, end stop 10.4 — **fail** |
| brake from max speed | end stop 10.1 — **fail** | pass |
| turn at 5 m/s | end stop 9.7 — **fail** | pass |
| stand still | pass | pass |
| sideways 0.3 / 0.5 m/s, sideways + push | not tracked (RMS error 0.3 / 0.5 / 0.4 m/s) — **fail** | same — **fail** |
| spin 0.5 / 1.0 rad/s | RMS error 0.35 / 0.24 rad/s — **fail** | 0.35 / 0.42 rad/s — **fail** |
| manoeuvre sequence, hand-over sequence | sideways and yaw not tracked — **fail** | same — **fail** |

Time on one loaded wheel or none, flat dash: IDH 43.5 %, stride-cpg v1 52.7 %.

Peak hip abduction across the forward scenarios: IDH 0.26–0.36 rad, stride-cpg v1 0.24–0.35 rad.

### Per scenario, measured o40 motor

| scenario | stride-cpg-idh v1 | stride-cpg v1 |
|---|---|---|
| 100 m flat, ideal | 17.3 s, end stop 16.3 — **fail** | 16.5 s, end stop 12.0 — **fail** |
| 100 m flat, realistic sensing | 17.0 s, end stop 16.8 — **fail** | 16.5 s, end stop 12.2, drift 11.0 m — **fail** |
| 100 m with 250 N push | 17.5 s, end stop 16.4, drift 12.8 m — **fail** | 16.6 s, end stop 15.5 — **fail** |
| 100 m grass field | **falls**, end stop 19.1 | **falls**, end stop 18.6 |
| brake from max speed | end stop 16.3 — **fail** | end stop 12.0 — **fail** |
| turn at 5 m/s | end stop 13.9 — **fail** | end stop 14.3 — **fail** |
| hand-over sequence | end stop 16.0, 9.5 ms self-contact — **fail** | end stop 14.4 — **fail** |
| stand still | pass | pass |
| sideways / spin / manoeuvre | as with the evaluator motor — **fail** | same — **fail** |

### Command sweep (flat ground, 10 s per command, speed reached)

| command | stride-cpg-idh v1 | stride-cpg v1 |
|---|---|---|
| vx 1 / 2 / 3 m/s | 1.18 / 2.23 / 3.08 | 0.99 / 2.11 / 3.32 |
| vx 4 / 5 m/s | 4.83 / 5.73 | 4.68 / 5.76 |
| vx 6 / 7 m/s | 5.81 / 5.82 | 5.85 / 5.85 |
| vy 0.25 / 0.5 m/s | 0.00 / 0.00 | 0.00 / 0.00 |
| yaw 0.5 / 1.0 rad/s | 0.10 / 0.74 | 0.11 / 0.56 |

No falls in either sweep.

### Conclusion

IDH did not make stride-cpg better at driving forward:
- about 1 s slower per 100 m;
- 2–3× more drift on flat dashes;
- knee end-stop impacts in every forward scenario, including the flat dashes, brake and turn that stride-cpg v1
  passes.

It tracks yaw somewhat better (1.0 rad/s: 0.74 reached against 0.56) and spends less time on one loaded wheel or none
(43.5 % against 52.7 %). The knee end-stop impacts and the inward-leaning legs remain the main problem for both
policies.

---

# DHAV-Hy — High-Speed Locomotion

Starter code for **Inter IIT Tech Meet 15.0 — High speed locomotion policy for a
wheeled quadruped** (xTerra Robotics).

Your job: train a blind RL locomotion policy that drives DHAV-Hy as fast as it can, without falling, while staying controllable. This repo
gives you a working train → evaluate loop so you don't start from zero. The
interesting work — architecture, reward design, curriculum, training
methodology — is yours.

Read `xTerra Robotics.pdf` in this repo for the full problem statement.

---

## 1. Submission contract — read this first

**The architecture in your committed code must match the weights in your
`final.pt`, at every commit.**

We reconstruct your policy from the runner/model files in your repo and load
your checkpoint into it. If the code at that commit builds a different network
than the one your weights were trained in, the load fails or — worse — silently
succeeds with the wrong shape and your policy behaves like noise. Either way we
cannot score you.

### What you submit: the `submission/` folder

```
submission/
  final.pt           your policy as TorchScript
  final_weights.pt   the raw checkpoint, weights only
  deploy.yaml        the contract the evaluator reads your policy through
  agent.yaml         the runner config it trained under
  MODEL_CARD.md      what the policy is and what it cannot do
```

All from the same run. `final.pt` must be **TorchScript** — we do not import
code from your repository, so a bare checkpoint only loads while your
architecture matches ours.

`scripts/export_final.py` produces both files and copies the two yamls:

```bash
python scripts/export_final.py logs/.../<run>/model_<N>.pt
python scripts/export_final.py --check submission/final.pt
```

It only knows the stock MLP actor, so if you changed the architecture you will
need to adapt it. Its docstring has the three-line recipe and the input/output
contract.

Replace the example that ships here.

Practically:

- Commit the architecture change **in the same commit** as the checkpoint it
  produced. Never push a `final.pt` from an architecture you have since edited.
- If you add layers, change widths, change the observation layout, change the
  history length, or swap the activation — that is an architecture change.
- Anything needed to reproduce your result end-to-end belongs in the repo.

**Check `deploy.yaml` before every push.** Open it and confirm the **velocity
limits** are what you actually trained against, along with the joint order,
action scales, PD gains and per-joint clips. A stale or wrong velocity limit
means your policy is replayed against a different actuator envelope than it
learned in, and it will underperform for reasons that have nothing to do with
your policy. Cheap check, expensive class of mistake.

Sanity check before you push: in a clean checkout of that exact commit, run

```bash
scripts/eval_hs_dhav1w.sh submission/final.pt
```

If that works, we can score it.

---

## 2. Setup

```bash
conda create -n dhav -c conda-forge python=3.12 && conda activate dhav
pip install -e .
pip install -r requirements.txt
```

`requirements.txt` lists the exact versions we develop against — a known-good
set rather than a hard floor. Install **torch from the PyTorch index** for your
own CUDA version rather than from that file; ours is a CUDA 12.8 build.

Verify:

```bash
python -c "import mjlab, torch, mujoco, xterra_loco; print('ok')"
```

Everything runs on MuJoCo via [mjlab](https://github.com/mujocolab/mjlab) with
`rsl_rl` PPO. No Isaac Sim required. We are not limiting you to mjlab though, feel free to try isaaclab

---

## 3. Quick start

**Train:**

```bash
scripts/train_hs_dhav1w.sh                        # background, nohup
FOREGROUND=1 scripts/train_hs_dhav1w.sh           # watch it
NUM_ENVS=1024 MAX_ITER=5000 scripts/train_hs_dhav1w.sh
scripts/train_hs_dhav1w.sh --seed 7               # extra args pass through
```

Checkpoints and `params/deploy.yaml` land under
`logs/him_rsl_rl/<experiment>/<run>/`.

**Watch training with TensorBoard.** Every run logs there by default:

```bash
tensorboard --logdir logs/
```

Then open <http://localhost:6006>. Point `--logdir` at `logs/` rather than a
single run and you get every run overlaid on the same axes, which is how you
compare two ideas. The curves worth watching first are the episode reward, the
per-term reward breakdown (which term is actually paying, and which is just
noise), episode length (are episodes ending early because the robot is
falling?), the action-noise standard deviation, and your curriculum level. A
run that has gone flat on all of them is finished — see the training guidance
below.

**Warm-start from an earlier policy** to train in stages:

```bash
python scripts/mjlab/train.py --task <task> --warm_start logs/.../model_500.pt
```

That transfers the actor and critic weights only; the optimizer, iteration
counter and curriculum all start fresh, so the new stage runs its full
schedule against an already-competent policy. It is different from `--resume`,
which continues the *same* run and restores the optimizer and iteration count
as well. The donor must have the same observation and action widths — loading
is strict, so a mismatch fails immediately rather than half-loading.

**Evaluate:**

```bash
scripts/eval_hs_dhav1w.sh <path/to/model_N.pt>
VIEWER=1 scripts/eval_hs_dhav1w.sh <ckpt.pt>      # watch it live
TERRAIN=1 scripts/eval_hs_dhav1w.sh <ckpt.pt>     # + terrain pass
```

This sweeps the command box and writes `runs.csv`, `summary.csv` and figures
under `analysis/hs_dhav1w/`. It reads the run's own `deploy.yaml`, so it
replays your policy with exactly the gains, action scales, joint order and
clips it trained with.

**Look at the robot:**

```bash
python -m xterra_loco.mjlab.assets.dhav1w.dhav1w_constants
```

---

## 4. Layout

```
scripts/
  train_hs_dhav1w.sh            training entry point (ignoreable)
  eval_hs_dhav1w.sh             evaluation entry point
  mjlab/train.py                the trainer the wrapper calls
  eval_policy_dhav1w.py         command-sweep evaluator
  sim2sim_mujoco_dhav1w.py      single-rollout MuJoCo driver + obs/action contract
  _*.py                         helpers: actuator model, scenes, contacts, analytics

xterra_loco/mjlab/
  assets/dhav1w/                MJCF, meshes, robot constants
  rl/                           the runner (architecture lives here)
  tasks/velocity/
    config/dhav1w/              env + PPO configs for the task
    mdp/                        rewards, curricula, observations, terminations,
                                domain randomization
  terrains/                     terrain generators
  deploy/                       writes deploy.yaml (the policy contract)
```

The two files you will spend most of your time in are
`tasks/velocity/config/dhav1w/phase1_highspeed_env_cfg.py` (env, rewards,
curriculum, terrain) and `tasks/velocity/mdp/rewards.py` (reward
implementations).

---

## 5. Know the robot

Most wasted weeks come from fighting a limit that is in the hardware, not the
reward table.

**Rolling tops out at ~3.44 m/s — the robot does not.** Wheels cannot exceed
40 rad/s, so rolling gives `40 × 0.086 m = 3.44 m/s`. That bounds the *wheels*.
This is a wheeled quadruped: past that point the wheels contribute no
propulsion and the legs have to. Whether you go there, and how, is the
interesting part of the problem.

(45 rad/s is the no-load intercept, where torque is zero — not a reachable
speed. `45 × 0.086 = 3.87 m/s` is a trap.)

What matters more than the ceiling is the **surplus torque left at the speed
you command**, which falls to zero as the wheels approach 40 rad/s. Budget for
that: near the top there is little left for slopes or acceleration.

**Legs:** hip and thigh 40 N·m at 19.03 rad/s no-load, the knee 80 N·m at
9.52 rad/s (same motor, 2:1 reduction). Leg limits rarely bind. The wheel is
what constrains you.

### Actuator torque falls with speed

**A motor's available torque is not constant.** A policy that assumes full
torque at full speed fails exactly where it matters — at the top of the dash,
where margin is thinnest.

**The endpoints are real; the curve between them is an approximation.** Max
torque and max speed per joint are correct. What the simulator draws between
them is a linear droop — the standard first-order BLDC model, not a measured
characterisation, and we may refine it. You do not need a perfect curve. You
do need something BLDC-shaped. Modelling *no* curve is what hurts: a flat cap
lets the policy believe in acceleration it cannot have.

Curves live in `xterra_loco/mjlab/assets/dhav1w/dhav1w_constants.py` —
`saturation_effort` (stall torque), `velocity_limit` (no-load speed),
`effort_limit` (flat cap on top). The simulator and `deploy.yaml` both read
from there, so a change reaches training and evaluation together. Note the
wheel's joint damping is derived from the two wheel speeds and must stay
consistent with `xmls/dhav1w.xml`.

### At zero command, stand in the robot's actual stance

When the velocity command is zero, your policy should settle into the stance
the hardware is calibrated to — `INIT_STATE`, recorded in `deploy.yaml` as
`default_joint_pos`:

```
hip 0.0 · thigh 0.65 front / 0.87 rear · calf −1.44 front / −1.37528 rear
→ base at 0.44049 m, all four wheels level
```

Nothing stops a policy drifting off it: a reward table that pays for progress
and says nothing about posture will happily settle into a crouch. That costs
you on the day — **we hand you the robot zero-calibrated in its standing pose,
and the dash starts from standing.** A policy whose "at rest" is lower and
splayed lurches into its own stance before the run begins, with 10 kg on top.

Check it: command zero, let it settle, compare against `default_joint_pos`. If
they disagree, add a posture penalty gated on near-zero command.

### Operating envelope

- payload ≥10 kg on top; COM shifts ±7 cm in x/y, +14 cm in z
- lateral push 250 N for 0.1 s
- surface friction unknown — part of the sim-to-real gap
- obstacles to ~10 cm, uneven terrain
- 70° pitch/roll = fall = run over

### These numbers may change, and some you should ask about

We are still developing DHAV-Hy; masses, inertias and actuator parameters may
be updated, and we will tell you when they are. Do not build anything that
depends on the third decimal place. If a model update breaks your policy
outright, it was overfitted to the characterisation — which is what fails on
hardware too.

PD gains, action scales, torque and velocity limits, joint limits, masses and
inertias are **characterisations, not hyperparameters**. Tuning them to make a
simulated policy faster just makes your simulation a worse model. Leave them
alone by default, and **ask us** before changing anything hardware-coupled.

## 6. Training guidance

**Any time you are not training a policy is wasted GPU time.** Queue the next
experiment before you analyse the last one.

**Warm-starting helps a lot.** Train something that works at modest difficulty,
warm-start from it, raise one thing, repeat. Two catches: observation and
action widths must be unchanged between stages, and anything scheduled on
iteration count restarts from zero.

**Stop once the reward and curriculum have converged.** Training on in hope of
improvement wastes resources. **~2 hours is usually enough to see whether an
idea works.**

**Tune PPO when you make big changes** — a new architecture, for instance.
Sweeping it against a fixed setup is rarely where the wins are.

**Keep decimation at 2 or 4.** We use 2.

**Too much domain randomisation hurts.** Randomise too hard and the policy
hedges across every world you showed it, which means slow.

**Curriculum design will be vital**, in our experience. What ships is
deliberately simple; we expect you to replace it.

## 7. Evaluation guidance

**Know the physics behind any number you quote.** Measured top speed is a
function of the ground it was measured on — wheel friction above all, then
payload, terrain and spawn height. When comparing two policies, confirm you
are comparing them on the same world; most surprising regressions are a
changed eval setting.

**Evaluate the whole command range, not your best point.** Good mean tracking
hides a failing high-command tail. A policy that tracks 1 m/s beautifully and
freezes above 2.5 m/s looks fine on average and scores badly in the dash.

**Low action-noise σ means smooth motion.** A converged policy drives σ down;
one still thrashing, or chasing a reward it cannot satisfy, keeps it high —
and high σ shows up as jitter on hardware.

**Remember what is scored.** Speed is the main criterion, but cost of
transport, yaw control at speed, push recovery and not falling all count, and
the real run is 60%. A great top speed with one fall scores zero on that run.

## 8. Things that will cost you time if you don't know them

- **The policy is blind.** No terrain information reaches the actor. If you add
  a privileged observation, it can only go to the critic — anything the actor
  sees must exist on the real robot from joint encoders and the IMU.
- **The critic may see more than the actor.** That asymmetry is free and useful.
- **The robot starts the dash from a standing pose.** Acceleration off the line
  is part of your time.
- **Only two attempts on hardware**, best counted. No re-run if the policy falls
  through its own fault.
- **`deploy.yaml` is the contract.** The trainer writes it next to every
  checkpoint — joint order, action scales, PD gains, per-joint clips, observation
  layout. The evaluator reads it. If you change the action or observation
  structure, make sure that file still describes it, or your eval silently grades
  something other than what you trained.
- **Change the history length if you want; do not change the ordering.** The
  number of frames the actor sees is yours to tune — more history gives the
  policy more to infer contact and slip from, at the cost of input width. The
  *layout* is not: the observation is term-major, each term holding its own
  frames contiguously, oldest first. If you rebuild that vector anywhere
  yourself, match it exactly. A wrong ordering raises no error at all — it just
  produces a policy that behaves like noise.
- **Check your GPU is not throttling.** If iterations are slower than you expect,
  look at clocks and memory before optimizing code.
- **Keep checkpoints you care about.** Copy a good `model_N.pt` somewhere safe,
  along with its `params/` directory — the architecture and activation cannot
  always be recovered from the weights alone.

---

## 9. Where to look in the code

| I want to... | File |
|---|---|
| change rewards / weights | `tasks/velocity/config/dhav1w/phase1_highspeed_env_cfg.py` |
| write a new reward term | `tasks/velocity/mdp/rewards.py` |
| change the command range or curriculum | `..._env_cfg.py` → `speed_levels` |
| change terrain | `..._env_cfg.py` → terrain config, `mjlab/terrains/` |
| change domain randomization | `tasks/velocity/mdp/domain_randomization.py` |
| change PPO hyperparameters | `tasks/velocity/config/dhav1w/rl_cfg.py` |
| change the network architecture | `xterra_loco/mjlab/rl/` and `rl_cfg.py` |
| change robot masses / actuators | `assets/dhav1w/dhav1w_constants.py`, `assets/dhav1w/xmls/dhav1w.xml` |
| understand the obs/action contract | `scripts/sim2sim_mujoco_dhav1w.py` (module docstring) |

## 10. Read the papers — recent ones

Blind high-speed locomotion is a fast-moving area, and the published work on
velocity curricula, history encoders, state estimation from proprioception and
terrain-robust reward design applies almost directly to this problem.

**Restrict yourself to work from 2023 onward, and prefer the newest.** The
field moved substantially after 2023, and a 2020-era paper will send you down
an approach that has since been superseded — you will spend a week
reimplementing something that a later paper shows is unnecessary. If you find
two papers solving the same problem, read the more recent one first and work
backwards through its references only if you need the background.

When you read, look for what the authors did about the things you are stuck
on: how they scheduled command difficulty, what went into the actor versus the
critic, how they kept a blind policy stable at speed, and what they randomized
and by how much. Those details are usually in the appendix, not the abstract.

Good luck.
