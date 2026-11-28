# Stride stability v1 — optional alternative

**Use this to test the stability-focused candidate. The team's default is still
[`submission/final.pt`](../../submission/final.pt); it has not been replaced.**

## 01 — Choose the version

| Version | Runnable policy | What to expect |
|---|---|---|
| Current default, speed bands v3 | `submission/final.pt` from the repository root | The team submission and its model card |
| This stability alternative | `policy/stride_stability_v1/01_policy/final.pt` | Better safety coverage in the comparisons below; not universally faster or hardware-ready |

Use each model with its corresponding `deploy.yaml`. Both contracts are byte-identical.

This alternative was built and compared against speed bands v2, the default before this branch. All comparisons
below are against that v2 default, not against the current `submission/final.pt`.

## 02 — Run or rebuild it

Load [01_policy/final.pt](01_policy/final.pt) with TorchScript. It accepts one
float32 observation of shape `(1, 360)` and returns 16 actions at 50 Hz.
Call `reset()` before each episode and call the policy once per control step.
The evaluator must construct observations using [deploy.yaml](01_policy/deploy.yaml).

From the repository root, with the project Python environment:

```bash
python -I policy/stride_stability_v1/02_source/build.py /tmp/stride-stability-build
```

The builder checks its shared network hashes, rebuilds outside the repository,
takes three of them (`gallop.pt`, `slow_calm.pt`, `stride_sprint.pt`) from `02_source/v2_nets/` because this
branch's `policy/nets/` holds newer versions of them,
and requires **zero action difference over 3,072 stateful replay steps** against
the included tested model. It never writes the default submission.
For a simulator run, explicitly select the alternative's model and deploy paths
in the team realism backtester. See [evaluation conditions](03_results/README.md).

## 03 — What improved, and what did not

- Matched development safety tests: **72/84**, versus **52/84 for the default**.
  Every case the default passed still passes. Full mission success, which also
  requires tracking/progress, is only **15/84** versus 12/84.
- Additional stop, transition and push checks: **32/32** over four further seeds,
  with maximum tilt **17.73°**. The default comparison covers the first 16 only:
  8/16 versus this version's 16/16.
- Four 60-second tests all pass: settled averages **5.58–5.68 m/s unloaded** and
  **5.88–5.94 m/s loaded**. The default is faster unloaded (6.43–6.66 m/s), but
  both of its loaded long runs ended in self-collision.
- Motor-request excess is lower than the default, but remains present. Loaded
  lateral RMS in the longer runs is **0.17–0.23 m/s**.

**Known failures:** one sprint-stop collision, sand and stairs failures, and
remaining tracking/motor issues. One passing stair case still reaches 56° tilt.
The default's full 4,640-run arena has not been repeated. There is no hardware
or thermal-safety claim. Read the [full results](03_results/RESULTS.md) before
choosing this version for any submission.

## 04 — Understand the change

The robust branch blends 75% stop-trained control actions with 25% of the earlier
fast actor's actions. A separate stop selector uses the trained stop actor near
zero command. The other specialists and the team's low/middle-speed routes remain.

The motor wrapper estimates joint acceleration from 40 ms of public velocity
history and intersects feasible PD targets now and 25 ms ahead. Prediction starts
after the first command magnitude of at least 6.5 m/s, then remains enabled through
braking until reset. Low-speed-only runs retain the original current-state clamp.

Inherited experimental routing releases confidence-triggered recovery after a
3-second startup and a 1-second fade when physical/noise guards are clear. Physical
and noise guards keep authority. These are explicit control rules, not a newly
trained confidence network. The forecast is an approximation under contact impacts.

## 05 — Folder guide

| Folder | Purpose |
|---|---|
| [01_policy](01_policy/README.md) | Exact tested TorchScript policy and deployment contract |
| [02_source](02_source/README.md) | Rebuild logic, candidate-specific actor exports and dependency hashes |
| [03_results](03_results/README.md) | Comparisons, longer-run measurements, failure diagnosis and evaluator provenance |
| [04_training](04_training/README.md) | Stop-training checkpoint and historical training-source snapshot |

## 06 — Notes

- Research identifier: `speed_preserve25`; display name: **Stride stability v1**.
- Tested archive SHA256: `a4a5828e3f5fa54f6e9a9895ab30f3c107a2983aa1b51c698197f9f8982aff82`.
- Baseline comparison commit: `894a4f814e9708ec44c838fbf45983e82fcedb2f`.
- Ten shared networks are read from `policy/nets/` and three from `02_source/v2_nets/`; two candidate
  exports are in `02_source/actors/`. Hash changes fail the rebuild explicitly.
- This folder is an optional evaluation package, not a second official submission.
