# iterations: the slow net's training code

The same experiment folders as the repo root's [`iterations/`](../../iterations/README.md), in the versions the slow
net's chain trained with. That table describes each folder; the names cannot change, because the saved `env.yaml` files
and the training trees (`slow_net/*/TREE.sha256`) refer to them by path. Files equal to the root's are stored once (see
the repo root's `COPIES.tsv`), so some folders here hold only their `__init__.py` until
`bash scripts/restore_copies.sh multi_net_policy_training/` (from the repo root) puts the rest back.

Only here:

| path | what it is |
|---|---|
| `knee_margin.py` | a calf-only knee-fold margin penalty, off unless `XTK_W` is set (tried, not used by the final policy) |
| (baseline scenes) | the three scenes the back-tester's examples use (bump strips 6 and 10 cm, a pavement plane) are in the repository's `xterra_loco/mjlab/assets/dhav1w/xmls/` |
