# Stride v3

This folder contains the training code and records behind our Stride v3 policy.
Read the sections in order; the numbers are a reading guide, not folder names.

## 01 — Understand the policy

Stride combines five actors (networks that choose robot actions): **control** for
normal movement, **pose** for body-position commands, **robust** for difficult
ground, **sprint** for speed, and **recovery** for disturbances. Six smaller
classifiers estimate sprint confidence and grip to help choose the actions.

Start with the [Stride model card](submission/MODEL_CARD.md) for the design,
training and limitations. Its results describe the original release and its
test conditions. For the newer optional candidate, see
[Stride stability v1](../../policy/alternatives/stride_stability_v1/README.md).
The combined team default remains unchanged.

## 02 — Find the right folder

Paths below are relative to this folder.

| Folder | What it contains |
|---|---|
| [submission/](submission/) | Stride's historical model card, actor settings and verification records. The repository's top-level `submission/` is the combined team policy. |
| [lineage/](lineage/README.md) | Training history: starting models, stage settings, saved code and which results were selected. Follow the two guides below. |
| [iterations/stride_control/](iterations/stride_control/) | The policy and training task: observations, rewards, commands, actor selection and historical benchmarks. |
| [scripts/stride_control/](scripts/stride_control/) | Commands to train, export (save a runnable policy), evaluate and verify Stride. |
| [tests/stride_control/](tests/stride_control/) | Checks for individual parts of Stride's implementation. |
| [backtester/](backtester/README.md) | Historical evaluation runner, measurements and framework checks. This is a partial copy; use PR #22 for new comparisons. |
| [xterra_loco/](xterra_loco/) | Stride-specific versions of shared robot and deployment files used by this training tree. |

## 03 — Follow the training history

1. [V2 ancestry](lineage/stride_control_v2/README.md): earlier checkpoints,
   control, sprint and terrain training, plus grip classifiers.
2. [V3 development](lineage/stride_control_v3/README.md): sprint refinement,
   a separate recovery branch, sprint-confidence classifiers and final assembly.

The flow is **starting models → training stages → selected actors and classifiers
→ combined Stride policy → verification**. Sprint and recovery have separate
training branches; they are not one continuous training run.

## 04 — Use Stride or evaluate it

The current Stride networks are in [policy/nets/](../../policy/nets/).
To rebuild **Stride alone**, run from the repository root:

```bash
python -I policy/split_stride.py join policy/nets /tmp/stride_v3.pt
```

Use it with [deploy.yaml](../../submission/deploy.yaml). This export contains
Stride's own actors and selection logic; it does not include the team's outer
slow/gallop routes or torque clamp. See [policy/README.md](../../policy/README.md)
for the full combined policy.

For new comparisons, use [PR #22's realism backtester](https://github.com/platipusperry13/xterra-central/pull/22).
Enable the agreed sensing and delay options explicitly: they are off by default.
Report ideal, realistic and hard conditions separately.

## Additional inherited folders

- [docs/](docs/README.md): see its guide for contents and restoration.
- [iterations/](iterations/README.md): see its guide for contents and restoration.
- [scripts/](scripts/README.md): see its guide for contents and restoration.
- [submission/](submission/README.md): see its guide for contents and restoration.
- [tests/](tests/README.md): see its guide for contents and restoration.
- [xterra_loco/](xterra_loco/README.md): see its guide for contents and restoration.

# MISC

Technical references and reconstruction details:

- **Renamed historical stages:** see the [lineage path map](lineage/path_renames.json).
  Saved run records retain original identifiers; guides and verification scripts
  use the current paths.

- **Original Stride release:** branch `stride-control/version-3`, commit
  [`d38256b3101e325fb989ae473565c5151772f811`](https://github.com/platipusperry13/xterra-central/tree/d38256b3101e325fb989ae473565c5151772f811).
- **Required evaluator:** branch `backtester/version-3`, commit
  [`4cca37f2af62af951bae3a9d9590dd941a06e661`](https://github.com/platipusperry13/xterra-central/tree/4cca37f2af62af951bae3a9d9590dd941a06e661).
  Organisers' physics is 0.5 ms RK4. Sensing presets and motor laws must also match
  when comparing results.
- **Network checksums:** [policy/nets/SHA256SUMS](../../policy/nets/SHA256SUMS).
  The five actors and six classifiers are the files named `stride_*.pt`.
- **Historical reconstruction:** this folder is an overlay (only added or changed
  files), not a standalone training checkout. For historical retraining, use a
  separate checkout of the original release and follow its model card. Saved
  stage code and settings describe what each stage actually used.
- **Deduplicated files:** [COPIES.tsv](../../COPIES.tsv) lists copies stored
  elsewhere in this repository. From the repository root, restore this subtree
  with:

  ```bash
  bash scripts/restore_copies.sh outer_policy_training/stride_v3/
  ```

- **Artifacts kept on the original release branch:** raw stage checkpoints,
  classifier datasets and the original `submission/final.pt` / `final_weights.pt`.
  The restore command above does not download those artifacts.

## Files restored from COPIES

These files belong here but are stored once elsewhere. The restore command in
the Stride entry guide recreates them at these paths with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `pyproject.toml` | [outer_policy_training/pyproject.toml](../pyproject.toml) |
| `requirements-eval.txt` | [outer_policy_training/backtester/requirements.txt](../backtester/requirements.txt) |
| `requirements.txt` | [outer_policy_training/requirements.txt](../requirements.txt) |
