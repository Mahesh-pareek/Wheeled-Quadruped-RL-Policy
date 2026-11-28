# Stride Control

Training, export, evaluation and reconstruction entry points for the historical Stride policy.

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [augment_traction.py](augment_traction.py) | Preserve a prior gate dataset and append versioned new-gait trajectories. |
| [benchmark.py](benchmark.py) | Runs configurable screening cases and records motion, tracking, failures and declared-command-range checks. |
| [continue_stage.py](continue_stage.py) | Continue only from a parent checkpoint that passed its two speed smoke tests. |
| [export.py](export.py) | Converts a learner checkpoint and its parameters into a runnable actor package with explicit inference settings. |
| [export_mixture.py](export_mixture.py) | Reproducibly compose two frozen exports without changing their saved weights. |
| [export_sprint.py](export_sprint.py) | Compose the selected v1 controller and a separately validated sprint expert. |
| [export_traction.py](export_traction.py) | Rebuildable bundle of frozen experts and a sensor-only traction gate. |
| [fold_adapter.py](fold_adapter.py) | Make an explicitly derived warm-start actor from an optimized sprint adapter. |
| [full_battery.py](full_battery.py) | Runs the historical full scorecard battery at a shared command for matched policy comparisons. |
| [holdout.py](holdout.py) | Runs fresh-seed checks with initial-state changes, sensing noise, delay, payloads and pose commands. |
| [prepare_scheduled.py](prepare_scheduled.py) | Exports it21 variants with different turning gains and heading-memory settings for comparison. |
| [qualify_sprint.py](qualify_sprint.py) | Independent sprint qualification with explicit fresh seeds and failure gates. |
| [qualify_team.py](qualify_team.py) | Fresh paired 5 ms team-derived dash checks; separate from search cases. |
| [recover_timed_stage.py](recover_timed_stage.py) | Continue an interrupted recovery stage from its last atomic saved weights. |
| [recovery_campaign.py](recovery_campaign.py) | Run a finite environment smoke, then continue its actual last checkpoint. |
| [sanitize_exports.py](sanitize_exports.py) | Remove optional TorchScript source locations, checking exact action parity. |
| [search_adapter.py](search_adapter.py) | Seeded gait-adapter search using fixed physics and explicit safety rejection. |
| [speed_campaign.py](speed_campaign.py) | Versioned candidate packaging and matched, unchanged-physics speed tests. |
| [sprint_search.py](sprint_search.py) | Screen output adaptations using unchanged, independent evaluation physics. |
| [stage.py](stage.py) | Trains one named stage, exports its checkpoints and benchmarks the resulting packages. |
| [surface_suite.py](surface_suite.py) | Materialize extended surface stress cases for the team's backtester. |
| [team_dash.py](team_dash.py) | Adapter-search measurement using the current versioned, team-derived backtester. |
| [traction_data.py](traction_data.py) | Generate labeled simulation trajectories for a proprioceptive traction gate. |
| [train.py](train.py) | Registers the Stride training task and starts the inherited PPO trainer. |
| [train_traction.py](train_traction.py) | Train a small ensemble from simulator labels; keep trajectory-level validation. |
| [verify_lineage.py](verify_lineage.py) | Check the selected actors and training ancestry against preserved raw files. |
| [verify_package.py](verify_package.py) | Verify a composite submission against its reconstructible weight bundle. |
| [verify_v3.py](verify_v3.py) | Verify the submitted composition, raw training ancestry, and replay parity. |

## 03 — Execution order

1. **Train:** `train.py` starts PPO. `stage.py` packages and evaluates checkpoints;
   campaign/continuation scripts manage a sequence of those runs.
2. **Export:** `export.py` builds one actor package; mixture, sprint and traction
   exporters assemble the corresponding historical compositions.
3. **Evaluate:** benchmark, battery and holdout scripts produce historical
   measurements. For current qualification use PR #22 with explicit realism
   settings, not these old defaults.
4. **Verify:** lineage checks compare starting weights and saved source;
   package checks compare rebuilt actions with the saved export.

Run commands from a complete reproduction checkout, not this nested directory.
Use `--help` on the selected entry point after installing that checkout’s
requirements. Training commands consume compute and create new experiments;
reading these guides does not require launching them.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.
