# Model card — DHAV-Hy straight-dash fine-tune of the legs-only donor (it9_d, model_600)

A blind, single-policy velocity tracker for DHAV-Hy. It is a PPO fine-tune of the
legs-only donor `legs_v5lim` model_3999 (a bounding leg gait with braked wheels,
4–4.7 m/s, which circles with a zero yaw command). The fine-tune keeps the donor's
gait and env and adds pressure against heading drift and same-side wheel clashes.

## Overview

- **Task:** `xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1`, registered by
  `submissions/donor_finetune_history/source/iterations/it9_straight/`
- **Robot:** DHAV-Hy, 16 DoF (12 leg joints + 4 wheels)
- **Algorithm:** `rsl_rl` PPO with a mirror-symmetry loss (coefficient 0.2,
  `iterations.it3_symmetry_yaw.symmetry:mirror`, no data augmentation). Stock
  `MLPModel` actor and critic `[512, 256, 128]`, ELU, scalar Gaussian std.
- **Control:** 50 Hz. Legs use position targets; **wheel action scale 0**, so the
  wheels are held at 0 rad/s, as in the donor.

## Interfaces

`deploy.yaml` is authoritative.

- **Actor observation:** 360 dims (6-frame history), same layout as the donor.
- **Action:** 16 dims, FL, FR, RL, RR × (hip, thigh, calf, wheel). The wheel
  outputs have no effect.
- **Command bounds in `deploy.yaml`:** vx [−6, 6], vy [−0.5, 0.5] m/s. The policy
  was never trained for reverse; see limitations.

## Training

Three stages, each warm-started from the previous one:

1. **Donor:** `legs_v5lim` model_3999, trained by a teammate in the `legs_only`
   env (rebuilt unchanged in `it9_straight/donor_env/`).
2. **it9_a:** 1,500 iterations from the donor in the donor's own env, plus
   `heading_hold` −1.0, `yaw_rate_error` −0.5, a command mix with more straight
   zero-yaw envs (0.2 → 0.4) and the mirror loss.
3. **it9_d (this policy):** from it9_a model_1499, with
   `XT_HEADING_LONG=1 XT_W_HEADING=-3.0 XT_W_YAW=-1.5 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1`.
   - `XT_HEADING_LONG`: the heading reference no longer resets on each vx
     resample (every ~2.5 s), so the penalty sees long-horizon drift.
   - `XT_W_CLEARANCE` / `XT_W_SELFCOLL`: same-side front/rear wheel clearance and
     self-contact penalties.
   - `XT_PUSH_XY`: pushes up to ±1.1 m/s.

PPO settings (from `agent.yaml`): 4096 envs, seed 62, 24 steps per env, LR 1e-3
adaptive-KL (`desired_kl` 0.01), 5 epochs, 8 mini-batches, γ 0.99, λ 0.95,
entropy 0.01, clip 0.2, max grad norm 1.0. Trained in chunks on one A100.

**Checkpoint used:** `model_600.pt`, iteration 600 of the planned 1,500. It is
the latest checkpoint available when this PR was opened; training continues.

## Artifacts

| File | Purpose | SHA256 |
|---|---|---|
| `final.pt` | TorchScript actor, 360 → 16 | `6e64b0c422d45e0c83aba2215134203ea6661552bd39d3369606cf9edc3a029a` |
| `final_weights.pt` | raw rsl_rl checkpoint, iteration 600 | `5fbb941e130976a2ea2ddbc0e05adc8ccd91ccfe5bd263693ca287ebbcebad65` |
| `deploy.yaml` | action/observation/gain contract | `7cf8d6a47fe67951e4e6b583b8fbb77506a1eef92c0f2f12a1007b4a6bdda3d7` |
| `agent.yaml` | runner config | `62a76edfcaff3784fa18e6e404dd19664c6088bd84ff8f311d819a8986918cc4` |

The run folder (`model_600.pt` and `params/`) is
`it9_straight/runs/2026-11-05_00-41-59_it9_d/`; `final_weights.pt` is the same
file as `model_600.pt`.

## Evaluation

model_600 has not yet been through the full backtester and scorecard. The
history of earlier checkpoints, from
`submissions/donor_finetune_history/README.md` (quick scorecard v3, backtester
nominal mode, seed 42):

| | donor | it9_a model_1000 | it9_d model_300 |
|---|---|---|---|
| Quick scorecard total | 0.00 (gate FAIL) | 84.77 (PASS) | 86.29 (PASS) |
| Nominal 100 m | 24.63 s | 22.08 s | 23.71 s |
| vxmax unsteered 100 m finishes | 0/15 | 15/15 | 15/15 |
| Lateral offset at 100 m, mean | DNF (circles) | +36 m | −7 m |
| Heading change at 100 m, mean | 400–1,000° | +32° | +7° |

These scores are local simulator proxies, not official challenge results.

## Known limitations

- **Speed traded for straightness:** at heading weight −3, it9_d model_300 was
  about 1.6–2 s slower over 100 m than it9_a model_1000 and fell twice in the
  scorecard's low-speed tracking tests.
- **Wheels unused** for propulsion; the gait relies on braked wheels.
- **No reverse.** It inherits the donor's forward-only command range.
- **Slopes out of scope:** the `XT_SLOPES` run (it9_b) collapsed.
- **Same-side wheel clashes** can still occur in the bound's gather phase.
- **Not tested:** hardware.

## Reproducing

The training code is in `submissions/donor_finetune_history/source/iterations/`.
It was developed against a separate fork of this challenge repo (base commit
`50361b7`), so it is not runnable here as-is. Copy `iterations/` into the repo
root, then:

```bash
XT_HEADING_LONG=1 XT_W_HEADING=-3.0 XT_W_YAW=-1.5 XT_W_CLEARANCE=-2.0 \
XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 \
python iterations/train.py it9_straight --task xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1 \
  --warm_start it9_straight/warm/it9_a_model_1499.pt --num_envs 4096 --max_iterations 1500 --seed 62 --headless
python scripts/export_final.py logs/.../model_600.pt
python scripts/export_final.py --check submission/final.pt
```

That fork's `xterra_loco/deploy/mjlab_writer.py` exports the vx bound from the
speed curriculum's ceiling, which this repo's writer does not. Use the committed
`deploy.yaml` rather than a regenerated one.

Warm starts are bundled: the donor in `it9_straight/warm/donor_legs_v5lim/` (with `params/`) and it9_a model_1499 in `it9_straight/warm/it9_a_model_1499.pt`.

## Provenance

The donor's env and code come from the `legs_only/` submission. The fine-tune
code, CPU gates, evaluation history and earlier checkpoint packages are in
`submissions/`.
