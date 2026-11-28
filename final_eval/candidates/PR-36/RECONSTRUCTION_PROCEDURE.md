# Reconstruction procedure: PR #36 (stride ensemble v1)

Source: `stride-ensemble/version-1` @ `7decf5af4ee914c94cf8215576d7c19dbdd86cca`, extracted in `tree/`. Sources: the
PR's model card and build scripts, the author's answers of 29 Nov
(`docs/final_submission/author_answers/answers_PR36_questions.md`), and the checks run on 29 Nov in part A.

## 0. Prerequisites

| Item | Value |
|---|---|
| Inference rebuild | Python venv with torch 2.13.0, PyYAML; run from `tree/` with the tree on the path (`python -s -m …`, not `-I`). Verified on macOS arm64, torch 2.13.0, MuJoCo 3.10.0 |
| Training | PBS, 1 GPU and 16 CPUs per job, seed 42; experts packaged with torch 2.13.0+cu130 |
| Training physics | all three experts 2.5 ms × 8, impratio 100. `deploy.yaml` declares the same (`sim_dt 0.0025`, `decimation 8`) |
| Evaluation physics | 0.5 ms × 40 (DriveLab from PR #19 @ `19ae8dd` + the author's `scoring/`, not in a PR; PR #22 / #23 back-tester). Not tested at 5 ms × 4 |

## A. Verify and rebuild `final.pt` (verified 29 Nov)

```bash
cd tree
python -s scripts/stride_ensemble/verify_ensemble.py      # 9 checks, writes only to a temp dir
#   [PASS] agent.yaml byte-identical to the forward run's params/agent.yaml
#   [PASS] deploy.yaml = derive_contract(forward run) + ensemble policy_state
#   [PASS] forward package == fresh export of runs/stride-cpg_v1 sprint model_1999
#   [PASS] lateral package == fresh export of .../2026-11-27_03-54-41_lk_free/model_2950.pt - max diff 0
#   [PASS] spin package == fresh export of .../2026-11-27_04-47-58_bk_free/model_2850.pt - max diff 0
#   [PASS] submission/final.pt == ensemble rebuilt from the three packages - max diff 0
#   [PASS] final_weights.pt[forward|lateral|spin] == the three run checkpoints (actor + critic)
#   ALL CHECKS: PASS

E=experts/packages
python -s -m iterations.stride_ensemble.build --forward $E/forward_stride-cpg-v1/final.pt \
    --lateral $E/lateral_stride-locked-gate-v2/final.pt --spin $E/spin_stride-locked-bench-v2/final.pt --out <out>
```

The rebuilt archive's bytes differ from `submission/final.pt` (`181be260…` vs `3ae5a826…`, serialisation metadata). Its
actions match: the verifier's check 6 gives difference 0 over 5 commands × 80 steps.

Expected artefacts:

| File | sha256 |
|---|---|
| `submission/final.pt` | `3ae5a826e433f993964d75714e583f9ae32b00c0e6cd33e0ea2724cb7a52cfd4` |
| `submission/final_weights.pt` (three run checkpoints' actor + critic) | `dbcb24a387579cfa72b7b896057b63adcff0099c6e08c46970f2841f56034fd1` |
| `submission/deploy.yaml` | `2be5b16e876ad49a6fb328888ca265976eee1500477092a6a7f190378df771fc` |
| `submission/ensemble.json` | `f39ef14cee70859e2687e447a5023a2a191c886e08964685927c359b22f9363f` |

## B. Forward expert: stride-cpg v1 sprint (PR #29)

Code: `iterations/stride_cpg/`, `iterations/stride_control/`, `scripts/stride_cpg/`. Action space: a per-leg CPG oscillator
(0–5 Hz, `f = 5 × (0.5 + 0.5·a1)`) plus analytic IK; the policy sets amplitude, frequency and leg length plus bounded
joint corrections (±0.6 rad on thigh / calf). Leg motors on the measured curve (`iterations/stride_cpg/measured_envelope.py`):
- Driving side: `τ(ω) = min(38.71, 53.34 − 0.9759ω − 0.04997ω²)` N·m for 0 ≤ ω ≤ 24.3 rad/s, 0 above. Knee: ×2 torque,
  ½ speed.
- Braking side in training (`clip_effort`): the DC model's 40 N·m (×2 knee).

Trainer: `scripts/stride_cpg/train.py --task xTerra-StrideCpg-Dhav1w-v1 --sim_dt 0.0025 --decimation 8`. All variables
come from `stage_env` in `scripts/stride_cpg/stages.sh`.

```bash
export XT_PBS_PROJECT=<project>
bash scripts/stride_cpg/launch.sh s0
# the first S0 job stopped at model_200; resume to 3000, which also queues the five S1 actors (incl. sprint):
bash scripts/stride_cpg/launch.sh resume 2026-11-27_03-35-56_s0_base model_200.pt 200
```

| Run (`runs/stride-cpg_v1/`) | Envs, iterations | Variables | Checkpoint sha256 |
|---|---|---|---|
| `2026-11-27_03-35-56_s0_base` | 4,096, from scratch, stopped at 200 | as below | model_200 `1684b174840a55f264748c2dbdfe6bd1a7a38fd56413fb1b086d1e7df5334e7b` |
| `2026-11-27_04-34-31_s0_base` | resumed to 3,000 | as below | model_2999 `597b33e57f27936f69deeec826246979e484ff15a0b8266d4fb76efc8ba75b5a` |
| `2026-11-27_08-17-10_sprint` | 2,048, 2,000, warm start from s0 model_2999 | as below | model_1999 `2487ef6cd9d7768938482612217ab3e8f1b80abf2532bea384a6f0d482acbdd9` |

```text
s0_base: STRIDE_STAGE=s0_base STRIDE_PROFILE=mixed STRIDE_SPEED_CAP=9.5 STRIDE_GRID_EDGES=2,4,6,7.5,8.5,9.5
  STRIDE_LR=0.0003 STRIDE_LR_SCHEDULE=adaptive STRIDE_ENTROPY=0.005 STRIDE_INIT_STD=0.6
  STRIDE_SIM_DT=0.0025 STRIDE_DECIMATION=8 STRIDE_IMPRATIO=100 STRIDE_YAW_RATE=1 STRIDE_HEADING_TAU=20
  STRIDE_SYMMETRY=0.1 STRIDE_SAVE_INTERVAL=100 STRIDE_CLEARANCE_WEIGHT=200 STRIDE_PITCH_LIMIT_DEG=6
  XT_REAL=1 XT_REAL_DELAY_MS=20 XT_REAL_PAYLOAD_KG=12

sprint:  STRIDE_STAGE=sprint STRIDE_PROFILE=fast STRIDE_SPEED_CAP=9.5 STRIDE_GRID_EDGES=2,4,6,7.5,8.5,9.5
  STRIDE_GRID_START_SPEED=2 STRIDE_PROGRESS=10.0 STRIDE_STRAIGHT_LANES=18 STRIDE_FAST_BAND=2.0 STRIDE_DEFAULT_POSE=1
  STRIDE_LR=0.0001 STRIDE_ENTROPY=0.0005 STRIDE_SIM_DT=0.0025 STRIDE_DECIMATION=8 STRIDE_IMPRATIO=100 STRIDE_YAW_RATE=1
  STRIDE_HEADING_TAU=20 STRIDE_SYMMETRY=0.1 STRIDE_SAVE_INTERVAL=100 STRIDE_CLEARANCE_WEIGHT=200
  STRIDE_PITCH_LIMIT_DEG=6 XT_REAL=1 XT_REAL_DELAY_MS=20 XT_REAL_PAYLOAD_KG=12
```

Package with `iterations/stride_cpg/deploy.py` (→ `experts/packages/forward_stride-cpg-v1/final.pt`,
`9f2dbc9e79f04b75a12bd5cb14e50ef91829f09a16aae4585e4f058e0bed92d8`), then
`scripts/stride_cpg/strip_debug.py`. Check the contract with
`python scripts/stride_cpg/verify_contract.py runs/stride-cpg_v1/2026-11-27_08-17-10_sprint`.

**Known bug, fix before retraining:** the CPG clips targets to 0.95 × the joint limits (`cpg.py`, `deploy.py`). For the
knee's negative upper limit, 0.95 × (−0.86) = −0.817 rad, 0.043 rad past the mechanical stop, so the policy can command
straight into it. Shrink the limits towards the middle of the range, not towards zero. A staged retrain from v1
(knee-speed margin + end-stop-zone penalty) is in progress; it does not include this fix yet.

## C. Lateral and spin experts (stride-locked)

Code: `experts/stride_locked/code/` (local commit `b8e72e3`): PR #14's Stride stack trained from random weights.
4,096 envs, `cuda:0`, seed 42. Each stage auto-resumes its newest checkpoint after a walltime stop. The exact lines, from
the jobs' log headers:

```bash
# lateral (stride-locked-gate_v2), tag "lk"
SG_TAG=lk STRIDE_ACS=1 STRIDE_HEADING_TAU=20 GATE_W_GAP=-1.0 GATE_W_HIP=-0.5 GATE_W_HIPACC=-5e-6 \
  GATE_W_HIPVEL=-0.025 GATE_W_HEADING=-3.0 GATE_W_VY=4.0 bash gate_stage.sh locked 3000 4096 cuda:0
SG_TAG=lk STRIDE_ACS=1 STRIDE_HEADING_TAU=20 GATE_W_GAP=-1.0 GATE_W_HIP=-0.5 GATE_W_HIPACC=-5e-6 \
  GATE_W_HIPVEL=-0.025 GATE_W_HEADING=-3.0 GATE_W_VY=4.0 GATE_W_ACC=-1e-6 bash gate_stage.sh free 3000 4096 cuda:0

# spin (stride-locked-bench_v2), tag "bk": the same lines plus the measured-motor knobs
SG_TAG=bk <lateral locked line> STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 bash gate_stage.sh locked 3000 4096 cuda:0
SG_TAG=bk <lateral free line>   STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 bash gate_stage.sh free 3000 4096 cuda:0
```

Where the remaining settings come from:

| Source | Settings |
|---|---|
| `warm/control_experiment.json` | `STRIDE_DECIMATION=8 STRIDE_NOMINAL_FRACTION=0.65 STRIDE_PROFILE=control STRIDE_PROGRESS=3.0 STRIDE_SIM_DT=0.0025 STRIDE_SURFACES=mixed STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=8 STRIDE_YAW_RATE=1` |
| `gate_stage.sh` `locked` / `free` | `STRIDE_SCRATCH=1 STRIDE_SPEED_CAP=5.0`; `STRIDE_LR` 0.001 locked / 0.0003 free; `STRIDE_WHEEL_ARMATURE=20` (locked only: wheels held); `STRIDE_ANCHOR=0`; `STRIDE_SAVE_INTERVAL=50` |
| skipped recipe keys | `STRIDE_ITERATIONS`, `ENVS`, `SOURCE`, `PARENT_STAGE`, `TRIAGE`, `MODE`, `NAME`, `ANCHOR`, `SAVE_INTERVAL` |

The `free` stage warm-starts from the newest `*_<tag>_locked` checkpoint (model_2999 for both). Checkpoint chains, all in
`runs/`:

| Expert | Run | Checkpoint sha256 |
|---|---|---|
| lateral | `stride-locked-gate_v2/2026-11-26_22-11-57_lk_locked` | model_2950 `a0fdd9883aede27bb194b279294daa29b1149d5d5d96cf6acedac7ac99c71d9c` |
| | `…/2026-11-27_01-43-49_lk_locked` | model_2999 `5727c1270cb88a42cc52b04fedc3575bd8a8c0a3204dfc5200cc9cf00d072ede` |
| | `…/2026-11-27_01-48-22_lk_free` | model_750 `d280a7ed53970a0e139c2bef066a7d4ddcffe3ace64b7fb2550122b5e0f66565` |
| | `…/2026-11-27_02-43-04_lk_free` | model_1750 `fa61d521d87dd283f5309993f514e5adfa0bfd93682dad218bf0a71fe251551b` |
| | **`…/2026-11-27_03-54-41_lk_free`** | **model_2950 `9e05a1cd10ee79c676b1b83086d685e37c4e83d8fbb630d1ce6c9236a2393140`** |
| spin | `stride-locked-bench_v2/2026-11-26_22-13-55_bk_locked` | model_2850 `0402db37470a47593906d8c0d502e5fd04519004ca936cb915ab631e67e0aab1` |
| | `…/2026-11-27_01-44-14_bk_locked` | model_2999 `b05360bb124a4feabc3af411ec40a619dd3d5f1e3b0189e3eab99316a5f5c75e` |
| | `…/2026-11-27_01-55-51_bk_free` | model_2200 `cd4b71f72f47b62357fb56f9e2a124c34d3167429d19ed04d36a33ecbade6989` |
| | `…/2026-11-27_04-30-22_bk_free` | model_2400 `af656bc50b0fb300dfc79c02f895f08f0786089e8682e95152aed7274dc95f48` |
| | **`…/2026-11-27_04-47-58_bk_free`** | **model_2850 `1a7b709658c3db87e440973c5e80b8cb76c87653be3824c0e32dc7c9755ef5e5`** |

Export each from `experts/stride_locked/code/`:

```bash
python scripts/stride_control/export.py <ckpt> <run>/params <dest> --tau-i 20 --yaw-rate-blend 1.0
python scripts/stride_cpg/strip_debug.py ...        # identical actions over 1,024 steps
```

| Package | sha256 |
|---|---|
| `experts/packages/lateral_stride-locked-gate-v2/final.pt` | `d2e1ae7474a65f5bb09153962116ac318987059d6edd257fc6fd82edb80a6fb2` |
| `experts/packages/spin_stride-locked-bench-v2/final.pt` | `14a0a2f9d45806d1f1814d2e8deff1e3ac3b990d5876e812a1510dc36a36a81c` |

Each package's `manifest.json` records the export settings: actor width 372, symmetry 0, gain 0, τ_i 20, yaw-rate blend 1.0.

## D. Assemble

`python -s -m iterations.stride_ensemble.build ...` (part A). `deploy.yaml` = `derive_contract()` of the forward run's
`params/deploy.yaml`, with `policy_state` replaced by the ensemble's (router, experts, fade). Then run the verifier.

## E. Evaluate

The author's numbers: DriveLab (8 gates on 14 scenarios, 0.5 ms) and the PR #23 harness. With PR #28's layers, the
real preset gives 4.82 m/s (60/63 safe over 3 seeds) and hard 4.43 (19/21). The layered package is not this PR's
`final.pt`. Not done:
- a start from the repo stance (rear 0.87 / −1.375; every run spawned in `deploy.yaml`'s 0.65 / −1.44);
- a run at 5 ms × 4;
- Raspberry Pi timing (laptop: 2.3 ms per call, AMD Ryzen, 1 or 8 threads).
