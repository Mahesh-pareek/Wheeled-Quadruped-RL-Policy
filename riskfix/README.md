# riskfix: retrain both of PR #27's networks against the sim-to-real risks in its videos

This folder holds everything `submission/` was built from. The algorithm, numbers and limitations are in
[`submission/MODEL_CARD.md`](../submission/MODEL_CARD.md). Each risk, with its fix and status, is in
[`RISK_REGISTER.md`](RISK_REGISTER.md).
PR #27's own card is kept as [`PR27_MODEL_CARD.md`](PR27_MODEL_CARD.md), and its files are unchanged under `stride_hwfaith/`.

| Folder | What |
|---|---|
| `build/` | `swap.py` puts retrained actors into PR #27's `final.pt`; `extract_baseline.py` turned PR #17's baseline actor into a training checkpoint |
| `training/iterations/` | the task files that differ from PR #17's `stride_v3_training/iterations/stride_control` (PR #27's six plus `commands.py`), and `self_clearance.py` with the new same-side term. The it28 runner is PR #27's (`stride_hwfaith/training/iterations/it28_dynamics`) |
| `training/tests/` | `test_same_side_clearance.py`, `test_brake_lane.py`, `test_swap.py` |
| `training/hpc/` | the PBS chunk script, `launch_rf.sh` (shared recipes), and `round_1.sh` … `round_4.sh` (the arms of each round) |
| `training/runs/` | each link's `experiment.json`, `it28_dynamics.txt`, `params/` and source snapshot |
| `training/ckpts/` | each link's starting checkpoint |
| `eval/` | `reproduce.sh` (fresh-checkout re-run), the terrains (`scenes/`), PR #27 evidence frames, the back-test driver (PR #22's back-tester), the risk suite, the risk-film scripts, raw `summary.csv` per run, and the risk-film tables |

**Re-create the risk cases:** `bash riskfix/eval/reproduce.sh <PR #22 checkout> <out dir> risk risk_real` writes a video
per case and the risk table. [`RISK_REGISTER.md`](RISK_REGISTER.md#see-and-re-create-each-risk) maps every risk to its
case and timestamp. The generated terrains the suites need are in `eval/scenes/`, and the PR #27 frame strips are in
`eval/evidence/pr27/`.

Rebuild and check:

```bash
mkdir -p /tmp/pr27 && git show a439f24:submission/final.pt > /tmp/pr27/policy.pt   # PR #27's final.pt
python -I riskfix/build/swap.py /tmp/pr27 /tmp/out \
  --sprint submission/final_weights_sprint.pt --baseline submission/final_weights.pt
# /tmp/out/policy.pt has the same tensors as submission/final.pt (bytes differ only in TorchScript's save id)
python -I scripts/export_final.py --check submission/final.pt
```

Launch a round (cluster; paths as on the cluster, with this folder's files at `iterations/riskfix/` and
`iterations/stride_control/`):

```bash
ROUND=4 STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh b6     # one 1 h training link + a chained read-out
```

`launch_rf.sh` queues the training link before the read-out. If the read-out submission is refused (queued-job cap),
the training link is already queued: do not simply re-run the launcher.

Back-test a package (PR #22 checkout at `pr22/`, packages in `evals/pkgs/<name>/`):

```bash
bash riskfix/eval/eval_rf.sh "<tag>@<sprint run:N|->/<baseline run:N|->" "real hard ideal risk risk_real" [seed]
# -> evals/runs/<tag>__<suite>[_s<seed>]/summary.csv (the ones behind the model card are in riskfix/eval/results/)
```
