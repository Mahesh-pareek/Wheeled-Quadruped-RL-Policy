# Answers: questions on PR #36 (stride ensemble v1), 29 Nov 2026

These answers are for `stride-ensemble/version-1 @ 7decf5a`. Every value comes from the run records, the code or a test
run on 29 Nov. "Not tested" means exactly that.

---

## Contract and deployment

### Q1. Decimation 8 at sim_dt 0.0025: is that what the organisers should run? Tested at decimation 4 / 5 ms?

- **The policy step is the contract: 0.02 s (50 Hz).** `decimation: 8` and `sim_dt: 0.0025` in `deploy.yaml` are
  the **training** physics: all three experts trained at 2.5 ms × 8. They were carried over from the forward run's
  `params/deploy.yaml`, as PR check 1 requires.
- **Every evaluation ran in the organisers' evaluator physics at 0.5 ms × 40.** That's our DriveLab scoring and the
  PR #22 / #23 backtester. The organisers' sim2sim uses its own timestep and only needs `policy_dt` 0.02.
- **Not tested at 5 ms × 4.** On the robot, the 200 Hz inner loop is the motor PD loop. It doesn't change the policy
  rate, so the policy must still be called every 20 ms with the 6-frame history.

### Q2. Was a start from the repo stance (rear 0.87 / −1.375) tested?

- **No.** The organisers' sim2sim (and therefore all our evaluations) spawns the robot in `deploy.yaml`'s
  `default_joint_pos`: 0.65 / −1.44 on the rear legs.
- **Training also always started exactly at that pose** (`reset_robot_joints` position range 0).
- **What a repo-stance start would do:** the first observation would show the rear thigh / calf at +0.22 / +0.065 rad
  from default. The forward expert would pull them to its default in the first steps.
- **Targets aren't shifted.** The evaluator computes targets as `deploy.yaml default + scale × action`, so targets
  stay consistent as long as the organisers use our `deploy.yaml` defaults.
- **Return to the repo stance on RC loss** is outside the policy.
- **Risk:** probably low, but untested. We can run a repo-stance spawn test if needed.

### Q3. Why vx max 9.5? Could it be 6.0?

- **9.5 is the forward expert's training command range:** speed grid edges 2 / 4 / 6 / 7.5 / 8.5 / 9.5, cap 9.5.
- **It doesn't need commands above 6 to reach its top speed.** Command sweep (10 s per command):

  | command (m/s) | 4 | 5 | 6 | 7 |
  |---|---|---|---|---|
  | reached (m/s) | 4.68 | 5.76 | 5.85 | 5.85 |

  Anything at or above about 6 gives about 5.85 m/s.
- **So vx max 6.0 would give the same top speed with much smaller tracking error at full stick** (about 0.15 m/s
  instead of about 3.6 m/s). This is a contract-only change: the command is in the policy's trained range, and an
  input clip can enforce it.
- **Caveat:** it overshoots mid-range commands (4 → 4.68, 5 → 5.76).

### Q4. Per-step timing? Does ONNX / trace keep the oscillator and router state?

- **Laptop timing:** torch 2.13 CPU, AMD Ryzen (x86-64). `final.pt` takes **2.3 ms per step**; with the PR #28 layers,
  **3.0 ms**. Thread count (1 or 8) makes no difference.
- **Raspberry Pi 4B: not measured.** The Pi's cores are several times slower, and the cost here is mostly TorchScript
  interpreter overhead from the control flow (three experts, router, oscillators), not maths. **This must be measured
  on the Pi** against the 20 ms budget.
- **Tracing / ONNX does not keep the state correctly.**
  - `torch.jit.trace` runs, but freezes the router's and the reset logic's `if` branches at whatever the example
    input chose.
  - The state (oscillator phase and amplitude, heading filters, router mode and weights, 6-frame CPG history) lives
    in buffers changed in place.
  - Our `torch.onnx.export` attempt failed.
- **A faithful conversion needs** either running the TorchScript directly (libtorch / PyTorch on aarch64), or a
  rewrite with the state as explicit inputs and outputs. That's doable, but not done.

---

## Training and rebuild

### Q5. What is the "measured o40 leg curve"? Is it PR #28's bench P50 curve?

**The same curve.** It's defined in `iterations/stride_cpg/measured_envelope.py`:
- **Driving side:** τ(ω) = min(38.71, 53.34 − 0.9759ω − 0.04997ω²) N·m for 0 ≤ ω ≤ 24.3 rad/s, 0 above. That's the
  organisers' p50 fit over 12 units, hip / thigh.
- **Knee:** ×2 torque, ½ speed.

These are the same coefficients as PR #28's clamp. **One difference, on the braking side:**

| | braking-side limit |
|---|---|
| stride-cpg training (`clip_effort`) | the DC model's constant clamp, 40 N·m (×2 knee) |
| PR #28's clamp (and our layered package) | flat at the 38.71 N·m plateau (×2 knee) |

Our scoring platform's "measured" motor model (`scoring/monitor.py`, `MeasuredActuator`) uses the same driving curve.

### Q6. Exact commands and environment for stride-cpg s0_base and sprint

**Launcher:** `scripts/stride_cpg/launch.sh`, on PBS with 1 GPU and 16 CPUs per job, seed 42.

**Commands:**
```bash
export XT_PBS_PROJECT=<project>
bash scripts/stride_cpg/launch.sh s0
# the first S0 job stopped after model_200; resumed to 3000 total, which also queues the five S1 actors (incl. sprint):
bash scripts/stride_cpg/launch.sh resume 2026-11-27_03-35-56_s0_base model_200.pt 200
```

**s0_base:** 4096 envs, 3000 iterations, from scratch. Variables from `runs/.../s0_base/experiment.json`:
```
STRIDE_STAGE=s0_base STRIDE_PROFILE=mixed STRIDE_SPEED_CAP=9.5 STRIDE_GRID_EDGES=2,4,6,7.5,8.5,9.5
STRIDE_LR=0.0003 STRIDE_LR_SCHEDULE=adaptive STRIDE_ENTROPY=0.005 STRIDE_INIT_STD=0.6
STRIDE_SIM_DT=0.0025 STRIDE_DECIMATION=8 STRIDE_IMPRATIO=100 STRIDE_YAW_RATE=1 STRIDE_HEADING_TAU=20
STRIDE_SYMMETRY=0.1 STRIDE_SAVE_INTERVAL=100 STRIDE_CLEARANCE_WEIGHT=200 STRIDE_PITCH_LIMIT_DEG=6
XT_REAL=1 XT_REAL_DELAY_MS=20 XT_REAL_PAYLOAD_KG=12
```

**sprint:** 2048 envs, 2000 iterations, warm start from S0 `2026-11-27_04-34-31_s0_base/model_2999.pt`
(sha256 597b33e5…). Run `2026-11-27_08-17-10_sprint`, final model_1999:
```
STRIDE_STAGE=sprint STRIDE_PROFILE=fast STRIDE_SPEED_CAP=9.5 STRIDE_GRID_EDGES=2,4,6,7.5,8.5,9.5 STRIDE_GRID_START_SPEED=2
STRIDE_PROGRESS=10.0 STRIDE_STRAIGHT_LANES=18 STRIDE_FAST_BAND=2.0 STRIDE_DEFAULT_POSE=1 STRIDE_LR=0.0001 STRIDE_ENTROPY=0.0005
STRIDE_SIM_DT=0.0025 STRIDE_DECIMATION=8 STRIDE_IMPRATIO=100 STRIDE_YAW_RATE=1 STRIDE_HEADING_TAU=20 STRIDE_SYMMETRY=0.1
STRIDE_SAVE_INTERVAL=100 STRIDE_CLEARANCE_WEIGHT=200 STRIDE_PITCH_LIMIT_DEG=6 XT_REAL=1 XT_REAL_DELAY_MS=20 XT_REAL_PAYLOAD_KG=12
```

All of these come from `stage_env` in `scripts/stride_cpg/stages.sh`. The trainer is
`scripts/stride_cpg/train.py --task xTerra-StrideCpg-Dhav1w-v1 --sim_dt 0.0025 --decimation 8`.

### Q7. Exact `gate_stage.sh` command lines for the lateral and spin experts

**The exact lines, from the jobs' own log headers.** One tree (local commit b8e72e3), 4096 envs, `cuda:0`, seed 42.
Each stage auto-resumes its newest checkpoint after a walltime stop.
```bash
# lateral (stride-locked-gate_v2), run tag "lk"
SG_TAG=lk STRIDE_ACS=1 STRIDE_HEADING_TAU=20 GATE_W_GAP=-1.0 GATE_W_HIP=-0.5 GATE_W_HIPACC=-5e-6 \
  GATE_W_HIPVEL=-0.025 GATE_W_HEADING=-3.0 GATE_W_VY=4.0 bash gate_stage.sh locked 3000 4096 cuda:0
SG_TAG=lk STRIDE_ACS=1 STRIDE_HEADING_TAU=20 GATE_W_GAP=-1.0 GATE_W_HIP=-0.5 GATE_W_HIPACC=-5e-6 \
  GATE_W_HIPVEL=-0.025 GATE_W_HEADING=-3.0 GATE_W_VY=4.0 GATE_W_ACC=-1e-6 bash gate_stage.sh free 3000 4096 cuda:0

# spin (stride-locked-bench_v2), run tag "bk": the same plus the measured-motor knobs
SG_TAG=bk ...same as above... STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 bash gate_stage.sh locked 3000 4096 cuda:0
SG_TAG=bk ...same as above... GATE_W_ACC=-1e-6 STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 bash gate_stage.sh free 3000 4096 cuda:0
```

**Where each setting comes from:**

| source | settings |
|---|---|
| `warm/control_experiment.json` (the recipe) | `STRIDE_DECIMATION=8 STRIDE_NOMINAL_FRACTION=0.65 STRIDE_PROFILE=control STRIDE_PROGRESS=3.0 STRIDE_SIM_DT=0.0025 STRIDE_SURFACES=mixed STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=8 STRIDE_YAW_RATE=1` |
| the script's `locked` / `free` cases | `STRIDE_SCRATCH=1 STRIDE_SPEED_CAP=5.0`; `STRIDE_LR` 0.001 locked / 0.0003 free; `STRIDE_WHEEL_ARMATURE=20` (locked only); `STRIDE_ANCHOR=0`; `STRIDE_SAVE_INTERVAL=50` |
| the environment (command line above) | everything else |

The script skips these recipe keys: `STRIDE_ITERATIONS`, `ENVS`, `SOURCE`, `PARENT_STAGE`, `TRIAGE`, `MODE`, `NAME`,
`ANCHOR`, `SAVE_INTERVAL`. The **free** stage warm-starts from the newest `*_<tag>_locked` checkpoint (model_2999 for
both).

**Checkpoint chains (as used):**
- **lateral:** `lk_locked` 2950 → 2999 → `lk_free` 750 → 1750 → **`2026-11-27_03-54-41_lk_free/model_2950`**
- **spin:** `bk_locked` 2850 → 2999 → `bk_free` 2200 → 2400 → **`2026-11-27_04-47-58_bk_free/model_2850`**

**Export:** `python scripts/stride_control/export.py <ckpt> <params> <out> --tau-i 20 --yaw-rate-blend 1.0`, then
`strip_debug.py`.

### Q8. Can the lateral / spin experts run alone in another tree at decimation 4 / 5 ms? Do their heading filters need state from steps when not driving?

- **The 5 ms × 4 physics:** probably fine, but not tested. They were trained at 2.5 ms × 8 and evaluated at
  0.5 ms × 40. What matters is the 20 ms policy step with the 6-frame history.
- **Heading filters: yes, they are stateful,** and only meaningful if updated every step. The state is a 20 s leaky
  integral and a 0.5 s filter of the yaw-rate error, fed into the network as 12 inputs over 6 frames. The error is
  gated by command speed (off below 0.3 m/s, fully on above 0.8 m/s):
  - pure spin (vx = vy = 0) leaves the filter idle;
  - sideways at 0.5 m/s is about 40 % gated in.
- **Ensemble v1 calls all three experts every step**, so their filters are always current.
- **In another tree, do one of these:**
  1. Call them every step, even when they aren't driving (as we do).
  2. Call `reset()` on hand-in. A reset filter starts from zero error; that's what they saw at episode start in
     training.

  Don't hand in an expert with filter state frozen from seconds ago.

---

## Results

### Q9. DriveLab scoring: which commit, what are the "14 gates", how is the score computed, what is the "evaluator motor"?

- **Correction: there are 8 gates, checked on 14 scenarios.** "11 of 14" = 11 of the 14 scenarios passed every gate
  that applies to them.
- **Harness:** DriveLab from PR #19 (`drivelab/version-1`, head `19ae8dd`), with our scoring platform on top:
  `xterra-central-stride-cpg/scoring/` (not yet in a PR). It runs the organisers' evaluator loop at 0.5 ms substeps.
- **The 8 gates:**

  | # | gate | fails when |
  |---|---|---|
  | 1 | no fall | tilt ≥ 70° |
  | 2 | no self-collision | any contact between two parts of the robot |
  | 3 | no hard-stop impact | a leg joint reaches its MJCF stop faster than 1 rad/s |
  | 4 | real-motor torque | over the measured curve on more than 2 % of substeps |
  | 5 | straight line | drift > 10 m per 100 m (dashes) |
  | 6 | finishes | 100 m takes more than 40 s (dashes) |
  | 7 | sideways tracking | RMS error > 0.15 m/s |
  | 8 | yaw tracking | RMS error > 0.2 rad/s (spin in place) |

- **Score per scenario:** category scores of 0–100 (each measure mapped linearly from "bad" to "good"), weighted
  speed 3, stability 2.5, motors 2.5, safety 1.5, control 1, energy 0.5. The scenario score is **halved if any gate
  fails**.
- **Overall score:** the mean over the 14 scenarios. All thresholds and weights are in `scoring/weights.json`.
- **"Evaluator motor":** the organisers' sim2sim actuator model, a linear DC torque-speed law. **"Measured"** swaps
  in the o40 curve from Q5 (evaluation only; the physics step is unchanged).

### Q10. 13.1 kJ per 100 m: |τ·ω|, positive work only, or signed? Wheels included?

- **Positive mechanical work only:** Σ max(τ·ω, 0)·dt over every 0.5 ms substep.
- **All 16 joints, wheels included.**
- **Scaled to 100 m:** × 100 / distance travelled.
- Braking work (τ·ω < 0) is logged separately (`energy_brake_J`), not subtracted (`scoring/monitor.py`, `score.py`).

### Q11. Which force defines a "loaded" wheel?

- **More than 20 N**, on the wheel-ground contact force averaged over each 20 ms control step. Averaging per substep
  would chatter between 0 and full load.
- "One-wheel time" = % of control steps with **at most one** wheel above 20 N (`scoring/runner.py`). That's the same
  as your 20 N definition.

### Q12. Were router hand-offs tested while moving, e.g. vy 0.5 while vx rises through 1.0–1.3 m/s?

**Not before your question; tested now** (scenario `handoff_moving`, evaluator and measured motor). vy 0.5 is held
while vx goes 0.5 → 1.0 → 1.15 → 1.4 → 2.0 → 1.15 → 0.8 → 0:

| command vx / vy | reached vx / vy | expert driving |
|---|---|---|
| 0.5 / 0.5 | 0.58 / 0.51 | lateral |
| 1.0 / 0.5 | 1.15 / 0.52 | lateral |
| 1.15 / 0.5 | 1.32 / 0.51 | lateral |
| 1.4 / 0.5 | 1.59 / **0.01** | forward (vy dropped) |
| 2.0 / 0.5 | 2.17 / **0.00** | forward |
| 1.15 / 0.5 (coming down) | 1.35 / **0.00** | still forward (hysteresis: re-entry needs vx < 1.0) |
| 0.8 / 0.5 | 0.84 / 0.52 | lateral again |

- **Safe:** no fall, no self-contact, clearance at least 28.5 mm, tilt at most 10°.
- **One knee touch at 3.8 rad/s** fails the strict 1 rad/s gate. The layered package behaves the same.
- **Limitation:** sideways motion is **dropped above 1.3 m/s**. The forward expert doesn't track vy, and coming back
  down, sideways only resumes below 1.0 m/s.

### Q13. Knee hard stops at 10–11 rad/s: CPG amplitude or the joint corrections? Is a fix in progress?

- **Mostly the joint corrections, plus a clamp bug.**
  1. stride-cpg v1's oscillator amplitude stays small, so most leg motion comes from the bounded residuals (±0.6 rad
     on thigh / calf); this is noted in PR #29.
  2. Evaluation shows the knee at its **straight-leg stop (−0.86 rad)**.
  3. **Bug found while answering:** the CPG clips targets to `0.95 × joint limits` (`cpg.py` and `deploy.py`). For the
     knee's negative upper limit, 0.95 × (−0.86) = **−0.817 rad**, which is **0.043 rad past the mechanical stop**,
     so the policy is allowed to command straight into it. It's in training and deploy alike. The fix is to shrink
     the limits towards the middle of the range, not towards zero.
- **Fix in progress (staged retraining from v1):** knee-speed margin plus an end-stop-zone penalty. The shared first
  stage (S1) **removed the knee hits on the evaluator motor in all 6 forward gate scenarios** (push and grass now
  pass). On the measured motor it passes the flat ideal dash, the brake and the turn, and the remaining hits are
  softer. The v2 and speed tracks build on it; S3 / S4 are waiting on the cluster scheduler.
- **The clamp bug isn't fixed in those runs yet.** It should be fixed before the next training round.

### Q14. PR #23-harness results for the torque-clamp-wrapped version?

**Yes, now complete** (same harness and presets as the PR #36 comment):

| preset | ensemble v1 | **ensemble v1 + layers** |
|---|---|---|
| real, seeds 42 / 1 / 2 | 4.97 / 4.86 / 4.70 (mean 4.84), 60 / 63 safe | 4.94 / 4.68 / 4.84 (mean 4.82), 60 / 63 safe |
| hard | 4.28, 18 / 21 safe | **4.43, 19 / 21** |
| rob | 4.49, 38 / 42 safe | 4.43, 37 / 42 |
| ideal21 | 4.82, 20 / 21 | 4.73, 20 / 21 |
| battery: safe, falls | 86 / 92, 4 falls | **88 / 92, 3 falls** |
| battery missions: flat / pose / terrain | **15 / 26** / 1 / 15 / 26 / 51 | 11 / 26 / 1 / 15 / 23 / 51 |
| arena: unsafe, falls, mean speed | 35 / 144, 26 falls, 4.07 m/s | 42 / 144, **16 falls**, 3.50 m/s |

**Reading:** the layers reduce falls (arena 26 → 16, battery 4 → 3) and help the `hard` preset. But arena
self-collisions rise, it's slower there, and it completes fewer flat missions. So the layered version is **better on
our platform (77.0 / 64.9 vs 75.8 / 64.1) but mixed on PR #23's harness**.

---

## Extra: the policy's frequencies

| frequency | min | max | where |
|---|---|---|---|
| **policy (control) rate** | 50 Hz | 50 Hz (fixed) | `policy_dt 0.02`; call exactly once every 20 ms |
| **CPG stride frequency** (per leg, chosen by the policy every step) | **0 Hz** (no stepping; pure rolling) | **5 Hz** | `f = 5 × (0.5 + 0.5·a1)`, clipped to [0, 5] (`STRIDE_CPG_FMAX = 5`) |
| amplitude response | — | time constant 0.05 s | how fast the stride amplitude follows the command |
| motor PD loop | — | training 400 Hz (2.5 ms); evaluation 2 kHz (0.5 ms); robot 200 Hz | the physics substep, not the policy |
