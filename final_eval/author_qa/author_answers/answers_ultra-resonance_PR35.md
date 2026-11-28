# Answers on PR #35 (omniswitch v1, on #31 riskfix and #27 hwfaith)

From: ultra-resonance · 29 Nov 2026 · for `docs/final_submission/author_questions/questions_ultra-resonance_PR35.pdf`

Read from `omniswitch/version-1` @ f9b2a87 (platipusperry13/xterra-central). Paths are relative to that branch unless
they start with `results/` (this repo, local eval runs). "Checked" means re-run or re-read for this sheet; "from
records" means taken from the PR's cards or our notes and not re-verified.

## Physics step and contract

**Q1. Has the tree been run at 5 ms x 4? Which should we assume on the robot?**

No. Every evaluation behind PR #27, #31 and #35 ran at the organisers' physics: 0.5 ms, RK4, impratio 100, policy
every 20 ms. That is PR #22's default `--physics organisers` preset, and it overrides the `sim_timestep` written in
a suite. Checked: `physics_timestep_s` is 0.0005 in every `summary.csv` under `risk_fixes/eval/results/` and
`omni_switch/eval/results/`, and in every local run since 23 Nov under `results/pr_evaluations/` and
`results/research_loop/`. The arena suites (`shove2`, `few`) ask for 0.005, but they too ran at 0.0005.

- Training: sprint rf2_s3, nominal rf4_b6, the hwfaith links and Stride v3 used 2.5 ms x 8 (`STRIDE_SIM_DT=0.0025`,
  `STRIDE_DECIMATION=8`, impratio 100). The omni net (it23 c) and the slow net used 5 ms x 4 (impratio 10).
- `submission/deploy.yaml`: `sim_dt 0.005`, `decimation 4` came over from PR #17's file unchanged. They don't
  describe the training of the four nets that drive the dash and the turns.
- For the robot, assume a 50 Hz policy (`policy_dt 0.02`), with the PD loop at the 200 Hz inner-loop rate in the
  clarifications. The physics step is a simulator setting only. Our evidence says the tree holds at 0.5 ms.
- Not done: a sensitivity run at 5 ms. It is one flag:
  `--physics training` (5 ms, implicitfast, impratio 10) or `--physics team` (5 ms, RK4, impratio 10) on the
  `real` / `hard` suites. We suggest running it before the final, and fixing the `deploy.yaml` comment to give the
  per-net training rates.

**Q2. Command ramp: 5 up / 3 down (tree.py), or deploy.yaml's "accel 5.0 when |vx| shrinks or crosses 0"?**

The two give the same numbers. `tree.py` describes the behaviour exactly; the `deploy.yaml` wording is loose.
Checked in `policy/blocks.py` `CommandRamp`:

- `step_up 0.1` per 20 ms tick = **5 m/s² when |vx| grows in the same direction**. This holds at any speed, not only
  at the start.
- `step_max 0.06` per tick = **3 m/s² when |vx| shrinks or the sign flips**.
- The ramp starts at 0 at episode start (backfilled history). It applies to `lin_vel_x` only; vy and yaw rate are not
  ramped.

`deploy.yaml` already lists `decel_mps2: 3.0` and `accel_mps2: 5.0`. Its `applies_to` line mixes the two cases.
Suggested replacement:
`applies_to: lin_vel_x only; towards or across 0 at <= decel_mps2, away from 0 at <= accel_mps2; seen vx starts at 0 at episode start`.

**Q3. With threshold 0 and recovery_confidence_threshold 0, does anything else read the three sprint-confidence
classifiers?**

No. You can remove them without changing a single action. Checked:

- They are read in one place only: `StrideV3.forward` (`policy/blocks.py` lines 116–139). Their filtered minimum,
  `sprint_score`, feeds three things:
  - `confidence_ticks`, through `> threshold`;
  - the sprint-only guard limits (`active_sprint`);
  - `rejected`, through `< recovery_confidence_threshold`.
- `StrideRetry` reads only `recovery_hold_ticks` and `guard_ticks`. Nothing logs `sprint_score`. The debug members
  are stripped from `final.pt`.
- The classifiers end in a sigmoid on inputs clamped to ±10, so `sprint_score` is always above 0 after the first
  tick. That makes `> 0` always true and `< 0` never true.
- Test: the tree rebuilt with the three classifiers replaced by a constant 1, compared with `submission/final.pt` on
  `build.py`'s 3,072-step sweep. **Max action difference: 0.0.**
- Keep the **grip** classifiers (`stride_grip_*`). They still cap robust's speed at 5.5 m/s on low grip.
- Time saved is small. On the Mac (1 thread) it was 1.10 ms per step with the classifiers and 1.19 ms without, which
  is within noise. Each classifier is about 19k parameters against about 0.5M for each actor. Time it on the Pi; don't
  expect much from this change.

```python
# replace the classifiers, then python -I policy/build.py-style sweep against submission/final.pt
class One(torch.nn.Module):
    def forward(self, obs): return torch.ones(obs.shape[0], 1)
m = tree.build(nets, deploy); m.inner.m.m.fast.m.classifiers = torch.nn.ModuleList([One()])
print(build.sweep(torch.jit.script(m), torch.jit.load("submission/final.pt")))   # 0.0
```

## Training records

**Q4. rf4_b6: which file is the shipped nominal net?**

**`submission/final_weights.pt`** (sha256 `eecb3f6e…bdfc`). It is `model_1996.pt` from the run folder
`2026-11-27_22-17-49_rf4_b6`: one PPO iteration on top of the 21:16 link's `model_1996`. Checked: its actor weights
equal `policy/nets/stride_nominal.pt` exactly (max difference 0.0 on all four layers).
`risk_fixes/training/ckpts/rf4_b6_link1_model_1996.pt` (sha256 `99d134bb…6848`) is the 21:16 parent. Its actor
differs from the shipped net by up to about 1e-3, so it is *not* the shipped file.

For the rebuild step, name the shipped net as
"rf4_b6 = `2026-11-27_22-17-49_rf4_b6/model_1996.pt` = `submission/final_weights.pt`, parent
`rf4_b6_link1_model_1996.pt`". `MODEL_CARD.md` line 22 says only `rf4_b6/model_1996.pt` and should name the folder.
The `params/` kept in the repo come from the 21:16 folder. The extra link ran with the same settings, because it was a
queue-retry duplicate.

**Q5. Are the full cluster run folders still on the cluster, and where?**

From records; not re-checked today, because SSH to Pragya was not available in this session. Paths are relative to
the bundle's `work_here/`:

| Links | Campaign folder | Run folders |
|---|---|---|
| hw_g, r3_a, r4_e, r6_a | `abhinav/hwfaith_v1_0137_23nov/` | `logs/him_rsl_rl/mjlab/stride_control/2026-11-23_*_{hw_g,r3_a,r4_e,r6_a}/` |
| rf1_s1, rf1_b1, rf2_s3, rf2_b3, rf3_b5, rf4_b6 (all four rf4_b6 folders) | `abhinav/riskfix_v1_0111_27nov/` | `logs/him_rsl_rl/mjlab/stride_control/2026-11-27_*_rf*/` |
| it23 c (omni net) | the it23 campaign folder under `abhinav/` (exact name not in our notes) | `logs/him_rsl_rl/mjlab/it23/phase1/` |

We have deleted nothing. The starting checkpoints of every link are also in the PR, so any link can be re-trained
without the cluster:

- `motor_curve_sprint/training/ckpts/` (`pr14_sprint_model_400`, `hw_g_model_699`, `r3_a_model_1599`, `r4_e_model_2499`);
- `risk_fixes/training/ckpts/`.

Before relying on the cluster copies, run `ls -d` on those paths.

**Q6. Exact launcher commands for the hwfaith links; keyed by arm like launch_rf.sh?**

Yes. Each round's launcher takes arm letters, and the run is named `<round>_<arm>`. On the cluster the scripts sit in
`scripts/hpc_iter/` of the iteration folder; in the PR they are in `motor_curve_sprint/training/hpc/`. Each `qsub`
is one standard-queue GPU link of up to 1 h (`chunk_it28.pbs`), which resumes from the newest `model_N.pt` in the run
folder. The shipped sprint's chain:

```bash
bash scripts/hpc_iter/launch_hw2.sh g             # hw_g: PR #14 model_400 -> 699, HW_LAW 0.5, flat, 1024 envs
bash scripts/hpc_iter/launch_r3.sh a              # r3_a: hw_g m699 -> 1599, ideal sensing + HW_LAW .6/.6 + smoothing, 4096 envs
bash scripts/hpc_iter/launch_r4.sh e              # r4_e: r3_a m1599 -> 2499, + realistic sensing (NFLAT)
STEPS=500 bash scripts/hpc_iter/launch_r6.sh a    # r6_a: r4_e m2499 -> 2998, + mixed surfaces 0.7 + XTC_W_ST -0.5 (PR #27 sprint)
STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh rf1_s1   # then rf2_s3 (PR #31 sprint, m3996)
```

- **Inputs:** `launch_r3/r4/r6` copy the source checkpoint into a new `2026-11-23_00-00-00_<run>/` folder, so the
  previous link's folder must exist. They also need `../.pbs_project` and `iterations/it27_sprint_cat/warm/model_400.pt`.
- **Read-outs:** `launch_r6.sh` (and `launch_rf.sh`) also queue a chained eval. If the second `qsub` is refused at
  the queued-job cap, the training link is already queued, so don't re-run the launcher.
- **Not shipped:** `launch_hw.sh` (round 1) and `launch_r2.sh` / `launch_r5.sh` are not in the PR. They are not in
  the shipped lineage.

## Results

**Q7. The R11 curb failure on hard seed 7 (cluster only): reproduced or explained since? Which container and MuJoCo?**

No. It has not been reproduced or explained since 27 Nov, and no new run has been made.

- Mac: arm64, MuJoCo 3.10.0 (project `.venv`, checked).
- Cluster: the bundle's `isaac-go2w.sif`, run through `run.sh`. We didn't record its MuJoCo version.
- Same machine: deterministic. A fresh Mac clone matched the risk table exactly.
- Between machines: the risk suite agrees case for case, and 20 of 21 `hard` seed-7 cases agree on safety.
- Our reading is a borderline case, not a bug: front-left against rear-left wheel at 57–423 N, with the same-side
  clearance only just enough.

To get Mac and cluster to agree, run `risk_fixes/eval/reproduce.sh` with `hard` and seeds 7, 8 and 9 on both
machines. Record `python -c "import mujoco; print(mujoco.__version__)"` inside the container, and judge R11 over the
seeds, not one run.

**Q8. 8 m/s cruise + 250 N shove safe on 2 of 4 seeds: which failed and how?**

Checked in `results/pr_evaluations/pr32_arena-v1_d25aaf4/shove2_pr31_s*` and `pr31_few_real` (seed 42).

- **Case:** `L6_ctrl_cruise80_5kg_250N`: flat, command 8 m/s, 5 kg payload, friction 0.35–1.25, motors 0.85–1.0.
  The shoves are 250 N for 0.15 s, sideways: +y at the front at 3.5 s, then −y at the rear at 5.0 s.
- **PR #35 equals PR #31 here:** OmniSwitch never engages at this speed, and PR #35's own seed-42 run matches.

| Seed | Result |
|---|---|
| 42 | safe (max tilt 46°) |
| 7 | safe (48°) |
| 43 | **fell at 5.27 s**, 0.27 s after the rear shove: tilt over 70°, rolled over (rear wheels touched, clearance 0) |
| 99 | **self-collision at 4.28 s**, 0.78 s after the front shove: FR calf against FR hip, 44 N, tilt 61° |

In both failures the shove drops the robot below 2.5 m/s, so the slow net (spikepush600) does the recovery.

The braking-with-shove case in the same suite, `L6_brk_6_08_mid_250N` (braking from 6 m/s, 250 N), self-collides on
**all 4 seeds**, and `L5mid_mid_brake6_08_shoves_bracket` fails on seed 42. That weighs more for the hh400 decision
than the cruise case does.

The PR #28 hh400 shove net, transplanted on 28 Nov, changed nothing on the `real` / `hard` / `risk` suites, but those
suites have no low-speed shove. It was never run on `shove2`. Run it with
`--variant` on the slow branch, seeds 42/7/43/99, before deciding.

**Q9. StandCalib knots: any data on grass, marble or with payload?**

No. All StandCalib and omni tracking data is flat, realistic sensing, seed 42, with no payload and nominal friction
(`omni_switch/eval/suites/vy_yaw*.json`). `omni_switch/README.md` lists as untested: strafing on rough ground or
low grip, shoves while strafing, and other seeds.

From campaign 01 we know the it23 c omni net stalls at full stick on marble and a +5° slope, so the dead zones will
probably move with grip. Worst case, a wrong knot gives some over- or under-shoot in standing strafe and turn. Above
0.5 m/s StandCalib does nothing. Suggested test: the `vy_yaw` suite on grass, marble and wet patches, with 5 and
10 kg, seeds 42/7. If the knots move, keep the flat ones; the brief scores tracking on the standard ground.

**Q10. Fresh branch for the final, or does #27 → #31 → #35 merge order still matter?**

Use a fresh branch. All three PRs are open and stacked: #35 targets #31's branch, #31 targets #27's, and #27 targets
`main`. `omniswitch/version-1` already holds all 17 commits, so nothing in #27 or #31 is missing from it, and merge
order only matters if we merge them one by one.

The final will also change the tree (classifiers removed, possibly hh400 and nets from #36/#37/#28). So:

1. Branch from `main`.
2. Bring over `omniswitch/version-1`'s tree in one commit, plus the final changes.
3. Close #27, #31 and #35 as superseded, linking the final PR.

Keep `policy/build.py --check` with difference 0 as the gate, and keep the old branches for the training records.
