# Reconstruction procedure: PR #35 (omniswitch v1)

Source: `omniswitch/version-1` @ `f9b2a879806bbd3271c82960a3168546e529f768`, extracted in `tree/`. It holds all 17 commits
of PR #27 → #31 → #35, so merge order does not matter. Sources: the PR's own READMEs, the author's answers of 29 Nov
(`docs/final_submission/author_answers/answers_ultra-resonance_PR35.md`), and the checks run on 29 Nov listed in part A.

## 0. Prerequisites

| Item | Value |
|---|---|
| Inference rebuild | any machine; Python venv with torch 2.13.0, PyYAML. Verified on macOS arm64, torch 2.13.0, MuJoCo 3.10.0 |
| Evaluation | PR #22 back-tester @ `4cca37f`, `--physics organisers` (0.5 ms RK4, impratio 100, policy every 20 ms) |
| Training | IIT Delhi Pragya PBS, bundle container `isaac-go2w.sif` via `run.sh`, 1 A100 per link; rsl_rl PPO in mjlab |
| Training physics | Stride-line nets (sprint, nominal, Stride v3): 2.5 ms × 8, impratio 100. Slow and omni nets: 5 ms × 4, impratio 10 |

`deploy.yaml` declares `sim_dt 0.005`, `decimation 4`. That came over from PR #17 unchanged and describes none of the
four nets that drive the dash and turns. Only the 20 ms policy step is the contract.

## A. Rebuild `final.pt` from the shipped networks (verified 29 Nov)

Run from `tree/`; outputs go outside the checkout.

```bash
bash scripts/restore_copies.sh                     # only needed for the stored-once training records (COPIES.tsv)
python -I policy/build.py <out> --check submission/final.pt
# built <out>/final.pt: 2,601,462 parameters, variant {}
# max action difference vs submission/final.pt over 3,072 stateful steps: 0
```

Switch disabled: OmniSwitch and StandCalib off must equal PR #31 (`riskfix/version-1` @ `72c60b2`, `final.pt` sha256
`bc9a1ed9be8ff7bf…`):

```bash
git show 72c60b2:submission/final.pt > <pr31_final.pt>
python -I policy/build.py <out_off> --variant '{"omni_switch": {"v_stand": -1}, "stand_calib": {"v_full": -2, "v_off": -1}}' \
    --check <pr31_final.pt>
# max action difference ... over 3,072 stateful steps: 0                       (verified 29 Nov)
python -I policy/build.py <out_on> --check <pr31_final.pt>
# max action difference ... 2.83                     switch on: differs only in the standing vy / wz segments of the sweep
```

The archive bytes differ between builds (serialisation metadata). The action check is the gate.

Expected artefacts:

| File | sha256 |
|---|---|
| `submission/final.pt` | `a8a54e86fb3304647a956754981ec0bd7e2faefedbf94f691e0a777429d0d81b` |
| `submission/final_weights.pt` (= rf4_b6 nominal checkpoint) | `eecb3f6ec98711169744d8a018d9032aa5480c59d7d62487247546f64991bdfc` |
| `submission/deploy.yaml` | `781503eddd0275295f7db434de8a562f8dda063344b6dcac7e4214ebb501d131` |

Network files are listed in `policy/nets/SHA256SUMS` and in `../architecture/FINAL_ARCHITECTURE.md`.

## B. Rebuild the networks

Each step yields one file in `policy/nets/`. Starting checkpoints of every training link are in the tree, so any link
can be re-run without the cluster copies. Retraining reproduces statistically, not bit for bit (GPU simulation is not
deterministic); re-exports from a stored checkpoint reproduce exactly.

### B1. Inherited Stride v3 networks (pose, robust, recovery, 3 sprint-confidence, 3 grip)

Unchanged PR #14 release (`router_build/inputs/stride_v3/policy.pt`, sha256 `939c7ec4f6dec998…`). Cut them out with
`python -I policy/split.py submission/final.pt policy/nets` and compare with `SHA256SUMS`.

### B2. Slow net `slow.pt` = spikepush600

Five warm-started stages in `slow_net/`; rebuild each stage's code tree with
`bash slow_net/rebuild_tree.sh slow_net/<stage> <out>`.

| Stage | Run | Recipe | Checkpoint (sha256 prefix) |
|---|---|---|---|
| 01_legs_only_mixed_terrain_joint_limits | v5lim | from scratch, legs only, mixed ground, joint-limit penalties, 4,000 it | model_3999 `e54baa5808e3b910` |
| 02_legs_only_yaw_fix | v6w5 | + yaw rate, yaw hold, hip-abduction mirror, 3,000 it | model_2999 `610d6636bc728b06` |
| 03_wheels_chain_end | it21b | wheels freed + heading, hard conditions, sprint: it10_sfw → it11_b → it16_c → it17_a → it18_f → it21_b | model_1600 `d6259c16ef7adb31` |
| 04_spike_thigh_clearance | spike600 | + trunk-spike / front-thigh clearance, 600 it | model_600 `a163cd6c28f3cc98` |
| 05_stronger_pushes | spikepush600 | pushes ±1.6 m/s; model_600 picked by arena falls | model_600 `8b31d7d503b0c099` |

These five checkpoints are byte-identical to PR #37's `outer_policy_training/slow_net/01–05`. The export is
`router_build/inputs/spikepush600/policy.pt` (`e93deb5112964734…`, the same file as PR #28's `slow_calm.pt`);
`policy/nets/slow.pt` (`56c4a4c7…`) is its stripped copy in this tree.

### B3. Omni net `slow_omni.pt` = it23 c model 2499

Code in `omni_switch/omni_net/it23_code/`. Warm start and anchor: it21_b model_1600 (stage 03 above). Recipe: it21_b's
knobs + `XT23_OMNI_W=2.0` (graded lateral / yaw tracking) + `XT23_OMNI_LANE=0.25` (a quarter of non-sprint,
non-standing envs get vx = 0 with lateral and/or yaw). Task `xTerra-Mjlab-Velocity-Omni-Dhav1w-Phase1`. The
training config is in `omni_switch/omni_net/{agent,env,deploy}.yaml` and `it23_code/MODEL_CARD_it23.md`; the cluster
launcher (`launch_it23.sh`) is not in the PR. Run folder on the cluster: `logs/him_rsl_rl/mjlab/it23/phase1/` under the it23
campaign folder in `work_here/abhinav/` (exact folder name not recorded). Strip TorchScript debug members before use.

### B4. Sprint `stride_sprint.pt` = rf2_s3 model 3996

Code: `motor_curve_sprint/training/iterations/` (overlay on `stride_v3/iterations/`). Each link is one standard-queue
GPU job of up to 1 h (`chunk_it28.pbs` for hw_g–r6_a, `chunk_rf.pbs` for the rf links) that resumes from the newest `model_N.pt` in its run folder; each link's
`experiment.json` holds its campaign variables and task-file hashes.

| Link | Iterations | Change | Start checkpoint in tree |
|---|---|---|---|
| warm | – | PR #14 `selected_sprint` model_400 (= PR #17 sprint) | `motor_curve_sprint/training/ckpts/pr14_sprint_model_400.pt` `5fff60e63af7a7b7` |
| hw_g | 0 → 699, 1,024 envs | flat, ideal sensing, `STRIDE_HW_LAW=0.5` | `.../hw_g_model_699.pt` `9d3de31b2643756d` |
| r3_a | → 1599, 4,096 envs | `STRIDE_HW_LAW=0.6 STRIDE_HW_LO=0.6`, action_rate −0.04, smoothness −0.02 | `.../r3_a_model_1599.pt` `fbf16c0a56b547fd` |
| r4_e | → 2499 | realistic sensing: IMU tilt filter τ 0.3–2 s, gyro bias 0.02, actuator delay ≤ 4 physics steps, observation delay | `.../r4_e_model_2499.pt` `fcb31b7a0c301220` |
| r6_a | → 2998 | mixed surfaces level 0.7, `XTC_W_ST=-0.5` (PR #27 sprint) | `risk_fixes/training/ckpts/r6_a_model_2998.pt` `bffd0dff4d2e6cf6` |
| rf1_s1 | → 3497 | brake lanes `STRIDE_BRAKE_FRAC=0.25`, `STRIDE_WHEEL_HIP=20`, joint_deviation_hip −0.5 | `.../rf1_s1_model_3497.pt` `e41438ea8ebaba90` |
| rf2_s3 | → 3996 | risk terms ×10: `STRIDE_AIR_DWELL=5`, wheel-under-hip 100, hips −2, joint-speed margin from 0.6 × no-load at −2, flat orientation −10, NaN guard | shipped as `policy/nets/stride_sprint.pt` |

```bash
bash scripts/hpc_iter/launch_hw2.sh g
bash scripts/hpc_iter/launch_r3.sh a
bash scripts/hpc_iter/launch_r4.sh e
STEPS=500 bash scripts/hpc_iter/launch_r6.sh a
STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh rf1_s1
STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh rf2_s3
```

In the tree the launchers are in `motor_curve_sprint/training/hpc/` and `risk_fixes/training/hpc/`; on the cluster in
`scripts/hpc_iter/` and `iterations/riskfix/hpc/`. `launch_r3/r4/r6` copy the source checkpoint into a new
`2026-11-23_00-00-00_<run>/` folder, so the previous link's folder must exist; they also need `../.pbs_project` and
`iterations/it27_sprint_cat/warm/model_400.pt`. `launch_r6.sh` and `launch_rf.sh` also queue a chained read-out; if the
read-out is refused at the queued-job cap, the training link is already queued, so do not re-run the launcher.
`launch_hw.sh`, `launch_r2.sh` and `launch_r5.sh` are not part of the shipped lineage.

### B5. Nominal `stride_nominal.pt` = rf4_b6 model 1996

Start: PR #17's baseline actor, `python -I risk_fixes/build/extract_baseline.py` → `risk_fixes/training/ckpts/baseline_warm.pt`
(`2d662cac8c91a1a0`).

| Link | Iterations | Change | Checkpoint in tree |
|---|---|---|---|
| rf1_b1 | 0 → 200 → 499 | carving lanes `STRIDE_CARVE_FRAC=0.3`, four-wheel support 0.5, wheel-under-hip 20, hips −0.5 | `rf1_b1_model_200.pt` `c35f66e662a4a9b4`, `rf1_b1_model_499.pt` `0ff3f6bd6934f84f` |
| rf2_b3 | → 998 | + 30 % curb-like tiles `STRIDE_STEPS=0.3`, flat orientation −10 | `rf2_b3_model_998.pt` `fd09d41fb9f88eef` |
| rf3_b5 | → 1497 | wheel-under-hip off (it caused R11), same-side axle distance ≥ 0.30 m at weight 1000 | `rf3_b5_model_1497.pt` `779915249d5f61ae` |
| rf4_b6 | → 1996 (+1) | same-side clearance `XTC_W_SS=-2` on 32 calf/wheel geom pairs per side, graded from 5 cm | parent `rf4_b6_link1_model_1996.pt` `99d134bbe66e59c6` |

```bash
STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh rf1_b1      # then rf2_b3, rf3_b5, rf4_b6
```

The exact variables per arm are the `KNOBS[...]` lines of `risk_fixes/training/hpc/launch_rf.sh`. Shared by every rf
link (`COMMON`): 2.5 ms × 8, impratio 100, `STRIDE_LR=0.00008`, IMU τ 0.3–2 s, gyro bias 0.02, train delay 4,
observation delay 0.5, mixed surfaces 0.7, `STRIDE_HW_LAW=0.6 STRIDE_HW_LO=0.6`, `XTC_W_ST=-0.5`. Baseline arms add
`BASE` (speed cap 7.0, heading τ 4, profile mixed); `rf4_b6 = rf3_b5 + XTC_W_SS=-2`.

The shipped file is `2026-11-27_22-17-49_rf4_b6/model_1996.pt` = `submission/final_weights.pt` (`eecb3f6e…`): one PPO
iteration on top of the 21:16 parent above, from a queue-retry duplicate link with the same settings. The parent's actor
differs by up to 1e-3, so it is not the shipped net. `params/` in the tree come from the 21:16 folder. Resumed links'
`experiment.json` shows the launcher's default warm start; the resume ignores it.

Cluster run folders (from records, not re-checked; run `ls -d` first): `work_here/abhinav/hwfaith_v1_0137_23nov/` and
`work_here/abhinav/riskfix_v1_0111_27nov/`, under `logs/him_rsl_rl/mjlab/stride_control/2026-11-2*_<run>/`.

## C. Assemble

1. `python -I risk_fixes/build/swap.py`: puts rf2_s3 and rf4_b6 into PR #27's `final.pt` (= PR #31).
2. `python -I policy/split.py submission/final.pt policy/nets`: writes the networks.
3. `python -I policy/build.py <out> --check submission/final.pt`: builds the tree from `policy/tree.py` SETTINGS and
   `policy/blocks.py`, then runs part A.

## D. Re-evaluate

```bash
bash risk_fixes/eval/reproduce.sh <PR #22 checkout @4cca37f> <out> risk risk_real real hard ideal
```

Runs repeat exactly on one machine. Between a Mac (arm64) and the cluster container, the risk suite agrees case for case
and 20 of 21 `hard` seed-7 cases agree (R11 curb case differs). Record `python -c "import mujoco; print(mujoco.__version__)"`
inside the container. Physics sensitivity, not yet run: `--physics team` (5 ms RK4, impratio 10) and
`--physics training` (5 ms implicitfast) on `real` / `hard`.
