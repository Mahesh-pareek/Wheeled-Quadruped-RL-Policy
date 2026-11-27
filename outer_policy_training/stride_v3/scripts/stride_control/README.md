# Stride Control

Training, export, evaluation and reconstruction entry points for the historical Stride policy.

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [augment_traction.py](augment_traction.py) | Preserve a prior gate dataset and append versioned new-gait trajectories. |
| [benchmark.py](benchmark.py) | Python implementation. Main entry points: `evaluate_one`, `jobs`, `main`. |
| [continue_stage.py](continue_stage.py) | Continue only from a parent checkpoint that passed its two speed smoke tests. |
| [export.py](export.py) | Python implementation. Main entry points: `export`, `main`. |
| [export_mixture.py](export_mixture.py) | Reproducibly compose two frozen exports without changing their saved weights. |
| [export_sprint.py](export_sprint.py) | Compose the selected v1 controller and a separately validated sprint expert. |
| [export_traction.py](export_traction.py) | Rebuildable bundle of frozen experts and a sensor-only traction gate. |
| [fold_adapter.py](fold_adapter.py) | Make an explicitly derived warm-start actor from an optimized sprint adapter. |
| [full_battery.py](full_battery.py) | Python implementation. Main entry points: `main`. |
| [holdout.py](holdout.py) | Python implementation. Main entry points: `cases`, `main`. |
| [prepare_scheduled.py](prepare_scheduled.py) | Python implementation. Main entry points: `main`. |
| [qualify_sprint.py](qualify_sprint.py) | Independent sprint qualification with explicit fresh seeds and failure gates. |
| [qualify_team.py](qualify_team.py) | Fresh paired 5 ms team-derived dash checks; separate from search cases. |
| [recover_timed_stage.py](recover_timed_stage.py) | Continue an interrupted recovery stage from its last atomic saved weights. |
| [recovery_campaign.py](recovery_campaign.py) | Run a finite environment smoke, then continue its actual last checkpoint. |
| [sanitize_exports.py](sanitize_exports.py) | Remove optional TorchScript source locations, checking exact action parity. |
| [search_adapter.py](search_adapter.py) | Seeded gait-adapter search using fixed physics and explicit safety rejection. |
| [speed_campaign.py](speed_campaign.py) | Versioned candidate packaging and matched, unchanged-physics speed tests. |
| [sprint_search.py](sprint_search.py) | Screen output adaptations using unchanged, independent evaluation physics. |
| [stage.py](stage.py) | Python implementation. Main entry points: `main`. |
| [surface_suite.py](surface_suite.py) | Materialize extended surface stress cases for the team's backtester. |
| [team_dash.py](team_dash.py) | Adapter-search measurement using the current versioned, team-derived backtester. |
| [traction_data.py](traction_data.py) | Generate labeled simulation trajectories for a proprioceptive traction gate. |
| [train.py](train.py) | Python implementation. Main entry points: module-level setup. |
| [train_traction.py](train_traction.py) | Train a small ensemble from simulator labels; keep trajectory-level validation. |
| [verify_lineage.py](verify_lineage.py) | Check the selected actors and training ancestry against preserved raw files. |
| [verify_package.py](verify_package.py) | Verify a composite submission against its reconstructible weight bundle. |
| [verify_v3.py](verify_v3.py) | Verify the submitted composition, raw training ancestry, and replay parity. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
