# stride_v3_release: Stride v3's own release package

Stride v3 as it was released on its own, before it became part of the team's `submission/final.pt`. The team's
submission is at the repository root; this folder is the record of Stride's settings and model card.

| file | what it is |
|---|---|
| `MODEL_CARD.md` | Stride v3's model card: design, training, evaluation and limitations. Its paths (`lineage/stride_control_v3/`, `submission/final.pt`, …) are those of Stride's original repository |
| `agent.yaml`, `deploy.yaml` | the release's learner settings and deploy contract (`deploy.yaml` is stored as a small patch against the root `submission/deploy.yaml`) |
| `experts/pose/` | the pose actor (body height, pitch and roll requests), an export of it11 model 600: `agent.yaml`, the export settings (`export.json`) and the actor's own training `training_deploy.yaml` |
| `experts/robust/` | the terrain actor, stage 07 of `../lineage/` (checkpoint 100): the same three files |

Near-copies are stored as patches and listed in the repo root's `NEAR_COPIES.tsv`; `bash scripts/restore_copies.sh
multi_net_policy_training/stride_v3/stride_v3_release/` puts the full files back.
