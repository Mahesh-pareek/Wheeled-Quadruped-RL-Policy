# Reconstruction procedure: PR #37 (speed bands v3)

Source: `speed-bands/version-3` @ `356637514e94790015a3a62035e2a8f6f827a6cb`, extracted in `tree/`. Compared with
`079e03c` (the commit the question sheet named), `3566375` only removes duplicate files: `COPIES.tsv`,
`scripts/restore_copies.sh` and one deduplicated `deploy.yaml`. The policy, the networks and `final.pt` are the same
files. The branch also contains PR #28 (v2) and its optional stability alternative, unchanged.

Sources: the stage records (`STAGE.md`) in the tree, the owner's answers of 29 Nov
(`docs/final_submission/author_answers/answers_speed_bands_v2_v3.md`), and the checks run on 29 Nov in part A.

## 0. Prerequisites

| Item | Value |
|---|---|
| Inference rebuild | Python venv with torch 2.13.0, PyYAML. Verified on macOS arm64, torch 2.13.0, MuJoCo 3.10.0 |
| Training | cluster GPU, 4,096 envs for gallop / slow stages, 1,024 for the sprint; rsl_rl PPO in mjlab; `cuda:0` |
| Training physics | gallop stages 01–09 and the slow nets: 5 ms × 4; gallop stages 10–13 and the sprint: 2.5 ms × 8 (`XT_DT=0.0025` / `STRIDE_SIM_DT=0.0025`), impratio 100 |
| Evaluation physics | every owner result: MuJoCo RK4 at 5 ms, impratio 100 (arena overrides `sim_timestep` only). Never run at the organisers' 0.5 ms |
| Seeds | 42 in each stage's `params/agent.yaml`, except gallop stage 05 and sideways slow-net stage 03 (1201) |

Retraining reproduces only statistically. Exports from the stored checkpoints reproduce exactly.

## A. Rebuild `final.pt` from the shipped networks (verified 29 Nov)

From `tree/`, output outside the checkout:

```bash
bash scripts/restore_copies.sh               # restores stored-once records listed in COPIES.tsv
python -I policy/build.py <out> --check submission/final.pt
# built <out>/final.pt: 2,958,726 parameters, variant {}
# max action difference vs submission/final.pt over 3,072 stateful steps: 0
```

Variants (SETTINGS keys only):
- `--variant '{"stride_nominal_net": "stride_nominal"}'`: the earlier build with Stride's own nominal net in its slot. The
  card's arena and top-speed tables describe this build.
- `--variant '{"clamp_on": true}'`: wraps the tree in the torque clamp. Not arena-tested.

Expected artefacts:

| File | sha256 |
|---|---|
| `submission/final.pt` | `21b083ae3c59cb2d7ed3694c9529c7579d1bf808ff23f1a2a9a502bfb23b7319` |
| `submission/final_weights.pt` (= sideways gallop stage 13, model_2400) | `fd636ec7d34f73bce0a758d7f0bb3c7c55eda0e297a450181aaa0f1c8d264602` |
| `submission/deploy.yaml` (identical to PR #28's) | `f230fa8fa4c1ccf98a14efca31ac3cb682fdfbd1e680569513e2ac5be6dbe894` |

## B. Gallop `nets/gallop.pt`

### B1. Shared stages 01–03 (legs only, wheels locked)

Trainer `gallop_chain/legs_only_trainer/`, task `xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0`. Apply
`gallop_chain/stages/0[12]_*/code.patch` for 01–02.

| Stage | Result | Checkpoint (sha256 prefix) |
|---|---|---|
| 01_bound_from_scratch | bound_sym, from scratch | model_3999 `2e1f690a13f2e7e3` |
| 02_bound_to_gallop | gallop_ft + gallop_gap | model_4200 `a393d7b4b2447ad3` |
| 03_yaw_tracking | gallop_yaw | model_5500 `037ad12bb38517e0` |

### B2. Sideways retrain of stages 04–13

From `gallop_chain/stages/03_yaw_tracking/model_5500.pt`. Per stage:
1. Apply the original stage's `gallop_chain/stages/<NN>_*/code.patch`.
2. Copy `gallop_chain/sideways_retrain/side_track.py` into `iterations/`.
3. Apply `side_track.patch` (stage 04: `side_track_04.patch`), a two-line hook at the start of `hard_conditions.apply`.
4. Run the driver with the original stage's exact knob line (`gallop_chain/stages/<NN>_*/STAGE.md`) plus the sideways
   knobs:

```bash
export PYTHONPATH=$PWD DHAV_REPO=$PWD CHAIN_TAG=<tag> HARD=1 ZERO_WHEELS=1 GALLOP=1 MOTOR=1 CLEAR_KNOBS=XTC_W=-1.0
export XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0      # stages 04-13: sideways tracking weight (stock 0.3), share of envs, hip deviation
export XTY_VSCALE=1.0:7.0:0.1                       # stages 09-13: sideways terms x1 up to 1 m/s, falling to x0.1 at 7 m/s
export XTY_STOCK_STRAIGHT=1                         # stages 12-13: raised weight only where |vy| >= 0.1
EXTRA_KNOBS=<stage's line> bash scripts/chain/chain_stage.sh <driver stage> <parent ckpt> 4096 cuda:0 <iters>
```

| Stage (`gallop_chain/sideways_retrain/`) | Checkpoint (sha256 prefix) |
|---|---|
| 04_wheels_freed_heading_features | model_500 `4ecf360bb410e218` |
| 05_hard_conditions_motor_limits | model_600 `eaa4b5503b7a83ce` |
| 06_sprint_tilt_calf_limits | model_1500 `3a454506d7871825` |
| 07_stiff_knee | model_799 `ac628d7198289e42` |
| 08_speed_cap_7_sideways_tracking | model_2400 `45106491187fa201` |
| 09_calf_limits_and_anchor_removed | model_2400 `15adafbb5c9119e7` |
| 10_physics_2p5ms (`XT_DT=0.0025`) | model_1200 `f3da087b1005ec6a` |
| 11_physics_2p5ms_continued | model_2400 `331deea152529f8d` |
| 12_commands_up_to_8p5 | model_2400 `f9125ee99a7fa95a` |
| 13_pushes_1p6_exported_gallop (driver `it17_a`, 2,401 it, run `2026-11-28_15-21-18_skp16_it17_a`) | model_2400 = `submission/final_weights.pt` `fd636ec7d34f73bc` |

Stages 10–13 moved to 2.5 ms because at 5 ms in training the gaits could not sprint (about 4 m/s). Stage 13 predates the
stage-14 payload bug: `motor_supply` is in neither its `code.patch` nor the sideways patches, so the v3 gallop trained
with a payload per robot. There is no stage 14 in v3.

### B3. Export

```bash
python iterations/it10_heading/make_submission.py submission/final_weights.pt \
    gallop_chain/sideways_retrain/13_pushes_1p6_exported_gallop/params sideways_gallop --sym 0 --vx 8.5
python policy/hip_clamp.py submissions/final/sideways_gallop <out> 25      # hip side-joint targets held to ±25°
# equals policy/nets/gallop.pt (max action difference 0, per STAGE.md)
```

## C. Slow net `nets/slow_calm.pt` (sideways)

Code trees via `outer_policy_training/slow_net/rebuild_tree.sh`. Each stage is the matching `slow_net/` stage with
sideways tracking added.

| Stage (`outer_policy_training/slow_net_sideways/`) | Run | Change | Checkpoint |
|---|---|---|---|
| 01_legs_only_mixed_terrain_joint_limits | v5lim | `slow_net/01` + sideways; from scratch, legs only, 4,000 it | model_3999 `d8524c821b28ce37` |
| 02_legs_only_no_veering | v6w5 | `slow_net/02` + sideways; 3,000 it | model_2999 `6866733512f3a71f` |
| 03_wheels_freed_heading_hard_conditions | it10_sfw, it11_b | + sideways and hip tuck-in penalty (seed 1201) | model_600 `35d1761b0ad23264` |
| 04_sprint_tilt_calf_limits_stock_rewards | it16_c | stock rewards (no sideways or hip knobs) | model_1500 `de0d75d3cb0a9ef5` |
| 05_fast_cap_and_cheetah_stages | it17_a, it18_f, it21_b | sideways weight falling with speed, no hip knob | model_1600 `b1abc1f30a4cd35c` |
| 06_spike_thigh_clearance | spike600 | `slow_net/04` + sideways | model_600 `3155fc2b6572b90a` |
| 07_pushes_1p6_exported_slow_calm | spikepush600 (driver `spike_push`, 401 → 801 it, run `2026-11-28_16-43-22_spike_push_spike_push`) | `slow_net/05` + sideways; pushes 1.1 → 1.6 m/s | model_600 `1f26f0864f326c9a` |

```bash
python iterations/it10_heading/make_submission.py model_600.pt params sideways_slow --sym 0 --vx 7.0    # no --add_gI
python policy/hip_clamp.py submissions/final/sideways_slow <out> 25
# equals policy/nets/slow_calm.pt (max action difference 0, per STAGE.md)
```

`slow_calm.pt` has the same 360-value observation and 16 actions as v2's spikepush600, but sym 0 and gI 0 (spikepush600:
sym 0.5 default, gI 12). It was only ever evaluated with its hip clamp, and never alone, only inside SlowNet with hh400.

## D. Shove net `nets/slow_shove.pt` (hh400, same file as PR #28's)

| Stage | Change | Checkpoint |
|---|---|---|
| `policy/training/slow_shove_01_retrained_current_robot` | spikepush600's recipe on the current `dhav1w.xml` | model_600 `97a3cbb05a8a9e1c` |
| `policy/training/slow_shove_02_final` | +400 it, heading_hold −2.5 → −4.0 | model_400 `dc13263a26487b41` |

The XML change is only the wheel inertia (current 0.0007 / 0.0012 kg m², the F2 router's run 0.0012 / 0.0022), which
affects only the two legs-only stages; every stage from it10_sfw on already used the current model
(`outer_policy_training/slow_net/LEGS_ONLY_STAGES.md`). Export
`make_submission.py … hh400 --add_gI 12 --vx 7.0`, then `iterations/it10_heading/strip_debug.py` (rebuild difference 0.0
on 1,024 random inputs).

## E. Sprint `nets/stride_sprint.pt` (gallop-trained, calf free)

```bash
git apply --directory=outer_policy_training/stride_v3 outer_policy_training/gallop_sprint/code.patch   # adds gate_stage.sh
cd outer_policy_training/stride_v3
# parent: a gain-12 export of submission/final_weights.pt (sideways gallop stage 13)
python scripts/stride_control/export.py --gain 12 --tau-i 4 --symmetry 0 <final_weights.pt> <params> <parent dir>
<knobs from 01's STAGE.md> bash gate_stage.sh warm 600 1024 cuda:0     # 01: run 2026-11-28_19-17-56_AT_sprint_skp16_s1_warm
<knobs from 02's STAGE.md> bash gate_stage.sh warm 2000 1024 cuda:0    # 02: run 2026-11-28_19-42-22_AT_sprint2_skp16_s2_warm
python scripts/stride_control/export.py --symmetry 0.5 --tau-i 4 model_1999.pt params <dir>
python ../../policy/hip_clamp.py <dir> <out> 25                     # equals policy/nets/stride_sprint.pt (diff 0)
```

- `--gain` calls `add_integral_gain`: for each of the 6 history frames, it adds 0.125 × gain × the yaw-rate input's
  first-layer weights to the heading-integral input. The actor then reads integrated heading error as extra yaw rate:
  heading hold without training.
- `--tau-i 4`: 4 s integrator. `--symmetry 0`: no mirror averaging.

| Stage (`outer_policy_training/gallop_sprint/`) | Change | Checkpoint |
|---|---|---|
| 01_sprint_from_sideways_gallop | v3 sprint recipe, 600 it, half the worlds on the measured leg curve (`STRIDE_BENCH_MOTOR=mix:0.5`) | model_599 `3aaa1946fb1a8167` |
| 02_sprint_longer_calf_free_exported_stride_sprint | +2,000 it, `STRIDE_FREE_CALF=1` (calf out of torque, joint-limit and joint-speed penalties) | model_1999 `33bbee6becb61819` |

Stage 02's knob line includes `STRIDE_TRAIN_DELAY=0`, `STRIDE_SURFACES=none` and `GATE_VY_SCALE=1.0:7.0:0.1`. The last
one scales sideways tracking to 0.1× above 7 m/s, which the owner gives as the cause of the sprint's heading drift
(3.3 m lateral over a 20 s dash on simulator motors, 9.8 m on measured ones). Fine-tunes without it are prepared but not
trained.

## F. Remaining Stride v3 networks

```bash
python -I policy/split_stride.py split     # pose, robust, recovery, sprint confidence x3, grip x3 from the Stride v3 release
python -I policy/split_stride.py join      # checks the split: 4,800 steps, difference 0
```

`stride_nominal.pt` is kept in `nets/` for the variant only; the shipped tree uses `gallop.pt` in the nominal slot.

## G. Build and clamp constants

`python -I policy/clamp_consts.py` regenerates `policy/clamp_consts.json`, needed only with `clamp_on`. Then part A.

## H. Evaluate

The owner's results come from the team back-tester at 5 ms. Arena re-run on the shipped file, simulator motors, 510 of
585 scenarios (4,045 runs per policy), interim:

| file | falls | unsafe | progress |
|---|---|---|---|
| v3 shipped | 346 | 741 | 0.706 |
| v2 (PR #28) | 138 | 501 | 0.715 |
| v3 as on the card (Stride nominal in its slot) | 334 | 849 | 0.709 |

No back-tester commit was recorded for the arena. Before comparing with other PRs, run it at the organisers' physics
(PR #22 back-tester @ `4cca37f`, `--physics organisers`).
