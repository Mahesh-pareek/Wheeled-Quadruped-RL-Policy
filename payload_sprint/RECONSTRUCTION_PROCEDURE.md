# Reconstruction procedure: H2p1r3

This file covers:
- part A: rebuilding `final.pt` from this folder;
- parts B–C: retraining the one network we trained, from the original PR #14 checkpoint onwards;
- part D: where the other 15 network instances come from;
- part E: re-running every evaluation number.

The architecture is in `architecture/FINAL_ARCHITECTURE.md`. Everything below was run on 29 Nov 2026.

Paths are relative to this folder (`payload_sprint/` in the repository); `../` is the repository root. The
repository root also holds the upstream training records this policy builds on, copied unchanged from PR #28
(`speed-bands/version-2` @ `ce57ef09833138d0d3e7a1aa7b2d8925baeb2b78`) and PR #35 (`omniswitch/version-1` @
`f9b2a879806bbd3271c82960a3168546e529f768`):

| Repository path | From | Used for |
|---|---|---|
| `../motor_curve_sprint/` | PR #35 | sprint links hw_g → r6_a: code overlay, launchers, start checkpoints, run records |
| `../risk_fixes/training/` | PR #35 | sprint links rf1_s1, rf2_s3: launcher, run records, checkpoints |
| `../stride_v3/` | PR #35 | the Stride v3 task code the sprint overlay sits on |
| `../policy/alternatives/stride_stability_v1/` | PR #28 | the stability tree, its two actors and the stop training |
| `../gallop_chain/`, `../scripts/chain/` | PR #28 | gallop net training (stages 01–14) |
| `../outer_policy_training/slow_net/`, `../policy/training/` | PR #28 | slow calm / shove net training |
| `../outer_policy_training/stride_v3/`, `../policy/split_stride.py`, `../policy/clamp_consts.py` | PR #28 | Stride v3 release split, clamp constants |

## 0. Prerequisites

| Item | Value |
|---|---|
| Rebuild and inference | Python 3.12 with torch 2.13.0 and PyYAML. Verified on macOS arm64 |
| Evaluation | MuJoCo 3.10.0, and the PR #22 back-tester @ `4cca37f2af62af951bae3a9d9590dd941a06e661` with `eval/backtester_pr32_on_4cca37f.patch` (part E) |
| Training | A PBS cluster with Apptainer and one A100-SXM4-80GB per link. The challenge's cluster bundle (container `isaac-go2w.sif` plus its `env/` and `tools/`) is launched by `training/code/scripts/hpc_iter/run.sh`; rsl_rl PPO on mjlab |
| Training physics | 2.5 ms × 8 (20 ms policy step), impratio 100 |

Folder layout:

```text
final.pt, final_weights.pt, deploy.yaml
architecture/FINAL_ARCHITECTURE.md
policy/        tree.py blocks.py stop_selector.py speed_blend.py latched_acceleration_clamp.py clamp_consts.json
               (PR #28 @ ce57ef0, policy/alternatives/stride_stability_v1/02_source, verbatim)
               build.py swap_sprint.py (ours), SHA256SUMS, nets/ (13 files), actors/ (2), templates/ (1)
training/      code/ (the training code the final links ran), runs/ (params, experiment.json, curves of every link),
               job_logs/ (PBS output, trainer logs, env files), ckpts/ (start and every link's last checkpoint),
               MODEL_CARD.md
eval/          run_eval.sh readout.py tiltcmp.py, suites/, scenes/, results/ (summary.csv of every cited run),
               backtester_pr32_on_4cca37f.patch
```

About the `final.pt` file:
- The `final.pt` shipped here (sha256 `465020ab…3081e`) is the file that was evaluated (`f8238a56…87f4a1`) with its
  TorchScript `*.debug_pkl` members removed. Those members record the export machine's paths.
- Nothing else in the archive changed. On 29 Nov the two files gave identical actions (maximum difference 0.0) on
  1,024 random stateful inputs and on the 3,072-step replay below.

## A. Rebuild `final.pt` (verified 29 Nov)

Run from this folder:

```bash
python -I policy/build.py /tmp/final-build          # --check defaults to ./final.pt
# inputs_hash_checked 21, sprint_matches_final_weights true,
# stateful_replay_steps 3072, max_action_difference 0.0  -> /tmp/final-build/final.pt
```

**What "rebuild" means here.** The rebuilt archive is not byte-identical: TorchScript serialisation embeds archive
metadata. The rebuild counts as exact when:
1. every input matches its recorded hash; and
2. the rebuilt module gives the same actions as `final.pt`, maximum difference 0.0 in float32, over a stateful replay
   that exercises every block.

`build.py` enforces both and exits non-zero otherwise.

What `build.py` does:
1. It checks the 21 hashes in `policy/SHA256SUMS`: 12 shared networks, 2 actors, the sprint template and 6 code and
   constant files.
2. It checks that `nets/stride_sprint.pt` carries exactly `final_weights.pt`'s actor.
3. It assembles `tree.build(nets, deploy, consts, OVERRIDES)` with
   `OVERRIDES = {"stride": {"threshold": 0.0, "recovery_confidence_threshold": 0.0, "sprint_rise": 0.02}}`.
4. It scripts the result and strips the debug members, then writes `<out>/final.pt`, `deploy.yaml` and
   `rebuild_check.json`.
5. It replays the result against the reference over PR #28's 3,072-step sweep (6 episodes × 512 steps):
   - forward ramps 0 → 9 and 9 → 0 m/s;
   - a sideways 0.4 episode and a yaw 0.5 episode;
   - reverse −0.8 from step 400;
   - a lean episode and small noise.

## B. Put a checkpoint's actor into the sprint network

```bash
python -I policy/swap_sprint.py final_weights.pt policy/nets/stride_sprint.pt
```

This copies `actor_state_dict["mlp.{0,2,4,6}.{weight,bias}"]` (8 tensors) into the `expert.core.core.*` tensors of
`policy/templates/stride_sprint_rf2_s3.pt` and saves the result.
- The template is PR #35's `policy/nets/stride_sprint.pt` (sha256 `264e69d3…0343`). Its MLP shape is fixed:
  372 → 512 → 256 → 128 → 16.
- Check, run 29 Nov: swapping in `training/ckpts/rf2_s3_model_3996.pt` reproduces the template's weights exactly. So
  the wrapper (command calibration, history, symmetry permutation, scales) is the one rf2_s3 was trained and shipped
  with.

## C. Train the sprint from scratch

### C0. Stage one iteration folder on the cluster

`run.sh` locates the container three levels above the iteration:

```text
<bundle>/                                  isaac-go2w.sif, env/, tools/   (the challenge's cluster bundle)
<bundle>/<workspace>/<name>/.pbs_project   one line: the PBS project code passed to qsub -P
<bundle>/<workspace>/<name>/<iteration>/   the iteration = the repo the jobs mount (DHAV_REPO)
```

Fill the iteration from the laptop. Run from the repository root; `$I` is the iteration's absolute path on the
cluster and `$H` is `user@login-node`:

```bash
rsync -a payload_sprint/training/code/ $H:$I/
rsync -a motor_curve_sprint/training/hpc/ $H:$I/scripts/hpc_iter/          # launch_hw2/r3/r4/r6.sh, chunk_it28.pbs, run.sh
rsync -a risk_fixes/training/hpc/launch_rf.sh $H:$I/iterations/riskfix/hpc/
scp motor_curve_sprint/training/ckpts/pr14_sprint_model_400.pt $H:$I/iterations/it27_sprint_cat/warm/model_400.pt
```

Then, on the login node, from `$I`, submit the links one at a time. Each launcher only calls `qsub`; the jobs run in
the container. Every link writes `logs/him_rsl_rl/mjlab/stride_control/<date>_<run>/` with `params/`,
`experiment.json`, the curves, and a `model_N.pt` every 50 iterations.

How a link runs (`chunk_it28.pbs` for hw_g to r6_a, `iterations/riskfix/hpc/chunk_rf.pbs` for the rf and pl links):
- It resumes from the newest `model_N.pt` in its run folder with `--resume true --load_run <folder> --checkpoint
  model_N.pt`. The iteration counter carries on, and training stops at `TOTAL_ITER`.
- A fresh run warm-starts from `WARM_CKPT`, which defaults to `iterations/it27_sprint_cat/warm/model_400.pt`. That
  file is always recorded in `experiment.json`, even on a resume.
- A link cut by the trainer timeout (`CHUNK_SECONDS`) ends at its last save.

### C1. PR #14 sprint → rf2_s3 model 3996 (PR #35's sprint)

The task code for these links is PR #35's:
- hw_g → r6_a ran on the overlay `../motor_curve_sprint/training/iterations/`, which sits on `../stride_v3/iterations/`;
- rf1_s1 and rf2_s3 ran on the riskfix code. That is `training/code/` with `STRIDE_PAYLOAD_MAX` unset, whose default
  of 5.0 keeps the old payload range.

Each link's `experiment.json` (in `../motor_curve_sprint/training/runs/` and `../risk_fixes/training/runs/`) records
its knobs and the hashes of its task files.

| Link | Iterations | Change | Input checkpoint | Output checkpoint (sha256 prefix, tracked copy) |
|---|---|---|---|---|
| hw_g | 0 → 699, 1,024 envs | flat, ideal sensing, `STRIDE_HW_LAW=0.5` | PR #14 `selected_sprint` model_400 (= PR #17 sprint), `5fff60e63af7a7b7` | `9d3de31b2643756d` `../motor_curve_sprint/training/ckpts/hw_g_model_699.pt` |
| r3_a | → 1599, 4,096 envs | `STRIDE_HW_LAW=0.6 STRIDE_HW_LO=0.6`, action_rate −0.04, smoothness −0.02 | hw_g 699 | `fbf16c0a56b547fd` `…/r3_a_model_1599.pt` |
| r4_e | → 2499 | realistic sensing: IMU tilt filter τ 0.3–2 s, gyro bias 0.02, actuator delay ≤ 4 physics steps, observation delay | r3_a 1599 | `fcb31b7a0c301220` `…/r4_e_model_2499.pt` |
| r6_a | → 2998 | mixed surfaces level 0.7, `XTC_W_ST=-0.5` | r4_e 2499 | `bffd0dff4d2e6cf6` `../risk_fixes/training/ckpts/r6_a_model_2998.pt` |
| rf1_s1 | → 3497 | brake lanes 0.25, wheel-under-hip 20, hips −0.5 | r6_a 2998 | `e41438ea8ebaba90` `../risk_fixes/training/ckpts/rf1_s1_model_3497.pt` |
| rf2_s3 | → 3996 | air dwell 5, wheel-under-hip 100, hips −2, joint-speed margin 0.6 at −2, flat orientation −10, NaN guard | rf1_s1 3497 | `3bef83a4e9d5be6c` `training/ckpts/rf2_s3_model_3996.pt` |

Launch commands (PR #35's, run in this order from `$I`):

```bash
bash scripts/hpc_iter/launch_hw2.sh g
bash scripts/hpc_iter/launch_r3.sh a
bash scripts/hpc_iter/launch_r4.sh e
STEPS=500 bash scripts/hpc_iter/launch_r6.sh a
STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh rf1_s1
STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh rf2_s3
```

Notes on the launchers:
- `launch_r3/r4/r6` copy the source checkpoint into a new `2026-11-23_00-00-00_<run>/` folder, so the previous link's
  run folder must exist.
- `launch_r6.sh` and `launch_rf.sh` also queue a read-out job whose evaluator files are not shipped. If that second
  `qsub` fails, the training link is already queued, so do not re-run the launcher. Evaluate with part E instead.
- The exact knobs per arm are the `KNOBS[...]` lines of each launcher.

### C2. payload10: rf2_s3 m3996 → pl_p1 m5098 (this submission's training)

**Code.** `training/code/` holds the files these links used:
- `iterations/{stride_control,it28_dynamics,payload10}`;
- `iterations/self_clearance.py` and `iterations/riskfix/hpc/chunk_rf.pbs`;
- `scripts/hpc_iter/run.sh` and `scripts/mjlab/train.py`;
- `xterra_loco/`, `pyproject.toml` and `requirements.txt`.

How it relates to the riskfix iteration that trained rf2_s3:
- It is a copy of that iteration. Checked by sha256 on 29 Nov, every one of these files is identical to the riskfix
  copy, except `iterations/stride_control/env_cfg.py`.
- That file's only change is a new knob at the `rigid_payload_reset` call: `"max_mass": 5.0` became
  `"max_mass": float(os.environ.get("STRIDE_PAYLOAD_MAX", "5.0"))`.
- For publication, names and cluster paths in comments were replaced by placeholders, here and in `training/runs/`
  and `training/job_logs/`. So the recorded `source_sha256` values match the cluster copies, not these files.

**Payload model** (`iterations/stride_control/events.py`, `rigid_payload_reset`, per episode):
- 65 % of episodes carry no payload (`STRIDE_NOMINAL_FRACTION=0.65`).
- The rest carry a box on the base:
  - mass uniform in 0–`max_mass`, or exactly `max_mass` in half of them ("corners");
  - centre ±7 cm in x and y (the corner cases at exactly ±7 cm), 14 cm above the base frame.
- Inertia is added via the pseudo-inertia matrix.

**Knobs.** `iterations/payload10/rf2_s3.env` is rf2_s3's exact environment, as one line. The launcher adds the arm's
knobs and writes the result to `run/envs/pl_p1_<N>.env`. The three links' env files (`training/job_logs/envs/`) are
identical, sha256 `9feddcf2f2615969…`:

```text
STRIDE_LEG_STD=0.15 STRIDE_WHEEL_STD=0.15 STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_DEFAULT_POSE=1
STRIDE_SIM_DT=0.0025 STRIDE_SAVE_INTERVAL=50 STRIDE_IMPRATIO=100 STRIDE_SYMMETRY=0.1 STRIDE_LR=0.00008
STRIDE_DECIMATION=8 STRIDE_PAYLOAD=rigid STRIDE_ENTROPY=0.0005 STRIDE_IMU_TAU=0.3:2 STRIDE_IMU_EXACT=0.3
STRIDE_GYRO_BIAS=0.02 STRIDE_TRAIN_DELAY=4 STRIDE_RESET_STD=1 STRIDE_OBS_DELAY=0.5 STRIDE_SURFACES=mixed
STRIDE_SURF_LEVEL=0.7 STRIDE_NOMINAL_FRACTION=0.65 XT28_DYN_COEF=0 STRIDE_HW_LAW=0.6 STRIDE_HW_LO=0.6
STRIDE_W_action_rate=-0.04 STRIDE_W_smoothness=-0.02 XTC_W_ST=-0.5 STRIDE_SPEED_CAP=9.5 STRIDE_PROGRESS=10.0
STRIDE_STRAIGHT_LANES=18 STRIDE_CLEARANCE_WEIGHT=200 STRIDE_HEADING_TAU=20 STRIDE_FAST_BAND=0.5 STRIDE_PROFILE=fast
STRIDE_BRAKE_FRAC=0.25 STRIDE_AIR_DWELL=5 STRIDE_WHEEL_HIP=100 STRIDE_W_joint_deviation_hip=-2
STRIDE_SPEED_MARGIN_FRAC=0.6 STRIDE_W_joint_speed_margin=-2 STRIDE_W_flat_orientation=-10 STRIDE_NAN_GUARD=1
STRIDE_PAYLOAD_MAX=10                                   # pl_p1's only addition
```

**PPO** (`training/runs/*/params/agent.yaml`):
- seed 42, 4,096 envs, 24 steps per env, 3 epochs, 4 mini-batches;
- learning rate 8e-5 fixed, γ 0.99, λ 0.95, clip 0.1, entropy 5e-4, desired KL 0.005, max grad norm 1.0, ELU.
- The symmetry loss is on (`STRIDE_SYMMETRY=0.1`).
- Task `xTerra-StrideDynamics-Dhav1w-v1`, entry `iterations/it28_dynamics/train.py`.

**Dynamics head.** The it28 next-state dynamics head is built and trained, but at `XT28_DYN_COEF=0` its input features
are detached from the actor. So its loss (weight 1) trains the head alone and never changes the actor, the only part
shipped.

**Run it.** First stage the start checkpoint (from the repository root):

```bash
ssh $H mkdir -p $I/logs/him_rsl_rl/mjlab/stride_control/2026-11-29_00-00-00_pl_p1
scp payload_sprint/training/ckpts/rf2_s3_model_3996.pt $H:$I/logs/him_rsl_rl/mjlab/stride_control/2026-11-29_00-00-00_pl_p1/model_3996.pt
```

This skips C1 by starting from its shipped output; it is identical to rf2_s3's own `model_3996.pt`. Then, on the login
node, from `$I`:

```bash
STEPS=400 bash iterations/payload10/hpc/launch_pl.sh p1     # link 1; after it ends, the same command for links 2 and 3
```

What `launch_pl.sh` does:
- It finds the newest `model_N.pt` of the newest `*_pl_p1` folder.
- It submits `chunk_rf.pbs` with `TOTAL_ITER = N + STEPS` on the `debug` queue (29 min wall, trainer timeout 1,380 s).
- `QUEUE`, `WALL`, `NUM_ENVS` and `CHUNK_SECONDS` override the defaults.

| Link | Job | Resumed from | Reached | Last save = next start | Run folder (`training/runs/`) |
|---|---|---|---|---|---|
| 1 | 211647 | model_3996 | 4335 (timeout) | model_4300 `8fa7445dcc45001b` | `2026-11-29_12-15-36_pl_p1` |
| 2 | 212186 | model_4300 | 4699 | model_4699 `c68af043280f113a` | `2026-11-29_13-10-28_pl_p1` |
| 3 | 212255 | model_4699 | 5098 | model_5098 `a6b34cb1d9436475` = `final_weights.pt` | `2026-11-29_13-33-19_pl_p1` |

Each run folder holds `params/{agent,env,deploy}.yaml`, `experiment.json`, the source snapshot and the TensorBoard
curves. Trainer logs are in `training/job_logs/jobs/pl_p1/`, and PBS output in `training/job_logs/pbs_logs/`.

Retraining reproduces statistically, not bit for bit: GPU simulation is not deterministic, and a timeout lands on a
different iteration. Parts B and A, from the stored checkpoints, reproduce exactly.

### C3. From a newly trained checkpoint to `final.pt`

Run from this folder:

```bash
cp <run folder>/model_5098.pt final_weights.pt
python -I policy/swap_sprint.py final_weights.pt policy/nets/stride_sprint.pt
python -I policy/build.py /tmp/new-build      # writes /tmp/new-build/final.pt, then reports the action difference
cp /tmp/new-build/final.pt final.pt           # the new policy; evaluate it with part E
```

With a retrained checkpoint the replay check against the old `final.pt` reports a non-zero difference and exits 1.
That is expected: the new policy is still written to `/tmp/new-build/final.pt`. Run `build.py` once more afterwards;
it must report 0.0 against the new `final.pt`.

### Arms tried and not shipped

Their records are in `training/runs/` and `training/job_logs/`, and their results in part E.

| Arm | Change from p1 | Result |
|---|---|---|
| `pl_p2` | `XTC_W_ST=-1` | 83/84 safe at m4699 |
| `pl_t1`, `pl_t2` | tilt arms from m5098: orientation −40, then roll/pitch rate −0.2 | no change in tilt |
| `pl_t4` | orientation −300, roll/pitch rate −1.0 (`launch_tilt2.sh`) | m5450: mean tilt −1.7° on hard, but 2 hard failures |
| `pl_t3` | orientation −150, rate −0.5 | stopped at iteration 5159; not evaluated |

## D. The other networks (unchanged, from PR #28)

All come from PR #28 @ `ce57ef0`, and their hashes are in `policy/SHA256SUMS`. Their training records are in this
repository at the paths below:

| File | Origin |
|---|---|
| `nets/gallop.pt` | gallop chain stage 14 model_1200: `../gallop_chain/stages/01–14`, run with `../scripts/chain/chain_stage.sh` |
| `nets/slow_calm.pt` | spikepush600: `../outer_policy_training/slow_net/01–05`, exported with `--add_gI 12 --vx 7.0`, mirror weight 0.5 |
| `nets/slow_shove.pt` | hh400: `../policy/training/slow_shove_02_final/` (on `slow_shove_01_retrained_current_robot/`) |
| `nets/stride_{pose,robust,recovery,sprint_conf_*,grip_*}.pt` | the Stride v3 release (PR #14, `../outer_policy_training/stride_v3/`), split by `../policy/split_stride.py` |
| `actors/moving_control.pt` | the stability alternative's fine-tuned nominal control actor, sha256 `6469b1ba…2c9b` (`../policy/alternatives/stride_stability_v1/`) |
| `actors/stop_control.pt` | corridor checkpoint `v57_corridor299` + 300 PPO stop-training updates (seed 57155, 2,048 envs): `../policy/alternatives/stride_stability_v1/04_training/` (code in `iterations/motion_control/`, launch and export in `scripts/motion/`, selected checkpoint `stop_training_checkpoint.pt`) |
| `policy/clamp_consts.json` | `python -I ../policy/clamp_consts.py` |

## E. Evaluate

### E1. Set up the back-tester

```bash
git clone <this repository> bt && git -C bt checkout 4cca37f2af62af951bae3a9d9590dd941a06e661
git -C bt apply "$PWD/eval/backtester_pr32_on_4cca37f.patch"          # PR #32: --leg-curve bench, --voltage-scale
cp eval/scenes/*.xml bt/xterra_loco/mjlab/assets/dhav1w/xmls/        # git-ignored in PR #22
```

Run these from this folder, so `bt/` is created beside it, and install the back-tester's requirements into the same
Python.

### E2. Run

Still from this folder:

```bash
bash eval/run_eval.sh bt . real real 42 /tmp/ev/H2p1r3__real_M1_s42
bash eval/run_eval.sh bt . real hard 7  /tmp/ev/H2p1r3__hard_M1_s7
bash eval/run_eval.sh bt . real ideal 42 /tmp/ev/H2p1r3__ideal_M1_s42
bash eval/run_eval.sh bt . kg10 real 42 /tmp/ev10/H2p1r3__real_M1_s42
bash eval/run_eval.sh bt . dash100 real 42 /tmp/video --video     # the 100 m video
```

Settings, all fixed in `run_eval.sh`:
- `--physics organisers` (0.5 ms RK4, impratio 100) with the measured motor curve (`--leg-curve bench`);
- fall rule "either".

Presets:
- **real**: hardware sensor noise, Mahony attitude estimator kp 0.5, 5 ms action delay.
- **hard**: as real, but 10 ms action delay, 5 ms observation delay, kp 1.0.
- **ideal**: true attitude, no sensor noise, no delays.

Suites:
- `real`: 21 cases. Full-stick 8.5 m/s dashes at 0 / 5 kg, grass / tussock / marble / wet / grip-drop / root
  3 and 6 cm / ±5° slope / 5° cross-slope dashes, 10 cm curb at 3 and 5 m/s, full stops on grass and marble, and a
  lane change at 7.
- `kg10`: the same at 10 kg, 18 cases, with duplicates removed.
- `dash100`: the 0 kg full-stick dash.

Case seeds are `sha256(seed, scenario, trial)`, so a subset suite reproduces the same cases. Runs repeat exactly on
one machine.

### E3. Expected results (`eval/results/`, Mac arm64)

| Model | real suite: safe, 6 seeds (1 2 3 4 7 42) × real + hard | mean speed score (real) | flat 100 m (real, s42) | worst tilt | kg10 (s42 + s7) |
|---|---|---|---|---|---|
| **H2p1r3 (this)** | **252/252** | 5.39–5.68 | 16.61 s | 31.8° | 34/36 |
| P5 (PR #28 alternative) | 252/252 | 4.82–4.97 | 19.50 s | 18.5° | 36/36 |
| H2 (PR #35 sprint, before payload training) | 251/252 | 5.14–5.47 | 16.53 s | 37.1° | 14/18 (s42) |

The speed score is the mean achieved forward speed over the suite, with unsafe cases counted as 0.

Ideal sensing (true attitude, no noise, no delay; seeds 42 and 7; `eval/results/ideal/`):

| Model | Safe | Speed score | flat 100 m (s42 / s7) | worst tilt |
|---|---|---|---|---|
| **H2p1r3 (this)** | 42/42 | 5.55 / 5.61 | 16.78 / 15.31 s | 26.6° |
| P5 | 42/42 | 5.18 / 5.19 | 17.50 / 17.41 s | 17.5° |
| PR #35 (omniswitch) | 42/42 | 6.14 / 6.28 | 13.58 / 13.77 s | 27.5° |

PR #35 is the fastest policy when sensing is ideal or realistic. Under hard sensing it is safe in 34 of 42 cases
(G2, 29 Nov). At 10 kg it is 17/18 with seed 42 (`eval/results/kg10/pr35__real_M1_s42`).

Video: `results/videos/H2p1r3_dash100_8.5mps_real_seed42.mp4` (not committed). It is the `dash100` run above:
16.61 s, safe, worst tilt 19.9°.

## F. Known limits

- **Tilt.** The sprint gait rolls about 7° RMS while sprinting, against about 3° for P5. Worst tilt per case is about
  20° on average, against about 13° for P5. Tilt penalties up to 30× (arms t1–t4) did not reduce it without costing
  safety.
- **10 kg.** Two failures in 36 runs: slope −5° and 5° cross-slope at 10 kg, seed 42. P5 has none.
- **Raspberry Pi 4.** Not timed yet. The graph is P5's, with 16 network instances per call.
- **Push.** The suites have no 250 N lateral push case.
- **Platforms.** The cluster container and the Mac can disagree on single cases; PR #35 saw one of 21 hard seed-7
  cases differ.
