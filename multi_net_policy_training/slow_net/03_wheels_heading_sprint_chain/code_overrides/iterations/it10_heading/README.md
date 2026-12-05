# it10_heading overrides (stages 03-05)

This folder holds what the stage's training tree had under `iterations/it10_heading/` beyond the repo's own
`iterations/it10_heading/`:

| folder | what it holds |
|---|---|
| `it9_e_model_1499/params/` | `agent.yaml`, `deploy.yaml`, `env.yaml` of it9_e checkpoint 1499, the donor of the earlier wheels-and-heading chain |
| `it10_sfw_model_500/params/` | the same three files of it10_sfw checkpoint 500, the next step of that chain |

The training tree kept both folders under `iterations/it10_heading/warm/`; `slow_net/rebuild_tree.sh` puts them back
there. Training does not read them: this chain starts from the legs-only net of stage 02, not from these checkpoints
(which are not in the repo). They are kept because they were part of the tree, so the rebuilt tree matches `TREE.sha256`.
Stages 04 and 05 hold the same two folders, as copies of these (listed in the repo root's `COPIES.tsv` / `NEAR_COPIES.tsv`).

The method, iterations and commands of it10_heading are in the repo's `iterations/it10_heading/README.md`, and the
it9_straight notes in `iterations/it9_straight/README.md`. The tree had slightly older copies of both READMEs; the
rebuild leaves those two files out.
