# Stability arms on PR #37

The papers from the PR #26 review, the ID Head and RMA, each applied alone to PR #37's four trained networks, plus
five combinations. Every arm fine-tunes #37's own checkpoints through the same three-stage curriculum. Nothing about
the networks changes: each export has #37's exact tensors (`scripts/stability/export.sh` checks this) and drops into
#37's tree unchanged.

## Files

**This package** (`iterations/stability/`, copied into each training tree):

| file | what |
|---|---|
| `knobs.py` | every `STAB_*` knob; all off by default |
| `env_hooks.py` | environment side: the terrain mix, ground materials, actuator delay, PD gain and noise randomisation, the measured motor curve, reward-weight edits and the new reward terms, self-contact sensors, rollout slots for the training-only targets |
| `learner.py` | learner side: CaT, the Kim et al. barrier, LCP, CAPS, the estimator and RMA heads, mirror augmentation for Stride, adaptive command scheduling, critic warm-up |
| `surfaces.py` | the nine ground materials, with values copied from the back-tester's tune scenes |
| `bench_motor.py` | the measured P50 actuator curve, from `gallop_sprint/code.patch`, plus a per-robot weaker-motor draw |
| `idh.py` | the Intrinsic Dynamics Head (the gallop port, unchanged) |
| `run.py` | entry wrapper: installs the hooks on the trained task only, then runs the tree's own entry script |

**Scripts** (`scripts/stability/`):

| file | what |
|---|---|
| `build_trees.py` | builds the three training trees (each is exactly its net's last training code) |
| `pack_bundle.sh` | assembles the cluster bundle |
| `robust_ckpt.py` | makes a trainable checkpoint for the robust net out of its export |
| `arms.sh` | the arm table and the curriculum |
| `stage.sh` | runs one arm × net × stage |
| `job.pbs`, `launch.sh`, `container.sh`, `topup.sh` | the PBS cluster |
| `export.sh` | exports an arm's nets and builds its `final.pt` |

## Checks run locally (CPU, 16 envs, 30 Nov 2026)

- **Each tree reproduces its net's last stage.** With no knob set, a run through `run.py` writes an `env.yaml` and
  `agent.yaml` identical to the stage's stored ones, apart from env count, iterations and run name. Checked for:
  - gallop stage 13;
  - slow-net stage 07;
  - sprint stage 02.

  The slow tree also matches all 151 files of its `TREE.sha256`.
- **Every export reproduces the shipped file.**
  - Re-exporting the stage-13 checkpoint gives `policy/nets/gallop.pt` with action difference 0.
  - The robust checkpoint built by `robust_ckpt.py` re-exports to `policy/nets/stride_robust.pt` with action
    difference 0 over 300 stateful steps.
- **Every method together.** All methods on at once on the gallop (`smokeALL2`) trains, saves and exports to the
  shipped tensor names and shapes (357,311 values).
- **C5 chained.** C5 ran S14 → S15 → S16 on all four nets.

## Calibrations the local checks forced (all in `knobs.py`)

| what | problem | change |
|---|---|---|
| Box-grid terrains | ran the model compile out of memory | heightfields and box pyramids only |
| CaT's low-body rule as a hard rule | fired on 33–42 % of steps | a soft rule on a 0.25 s moving average |
| Kim et al.'s walking limits for bobbing (0.35) and mirror symmetry (0.1) | infeasible for a gallop: 2.0–2.3 and 0.4–0.75 measured | 0.8 × the measured start |
| LCP at one fixed λ | its gradient term is 1/σ²-scaled, so the same λ means a different strength on each net | λ is set so the penalty starts at 0.1 on every net |
| IDH with the stability runner | the two runners' method names clashed | the stability runner's names are all prefixed `_stab` |
