# risk_fixes (riskfix, PR #31): retrain both of PR #27's networks against the sim-to-real risks in its videos

This folder holds everything `submission/` was built from. The algorithm, numbers and limitations are in
[`submission/MODEL_CARD.md`](../submission/MODEL_CARD.md). Each risk, with its fix and status, is in
[`RISK_REGISTER.md`](RISK_REGISTER.md).
PR #27's own card is kept as [`PR27_MODEL_CARD.md`](PR27_MODEL_CARD.md).

**Where the code changed:** the riskfix knobs are edits to PR #27's task files, each off unless its env knob is set, so
PR #17's and PR #27's recipes are unchanged: `motor_curve_sprint/training/iterations/self_clearance.py` (`XTC_W_SS`),
`motor_curve_sprint/training/iterations/stride_control/{env_cfg,rewards,runner}.py` and
`stride_v3/iterations/stride_control/commands.py` (carve and brake lanes).

| Folder | What |
|---|---|
| `build/` | `swap.py` puts retrained actors into PR #27's `final.pt`; `extract_baseline.py` turned PR #17's baseline actor into a training checkpoint |
| `tests/` | `test_same_side_clearance.py`, `test_brake_lane.py`, `test_swap.py` (each runs with `python -I <file>` from anywhere) |
| `training/hpc/` | `launch_rf.sh` (shared recipes and every arm of rounds 1–4) and the PBS chunk script |
| `training/runs/` | each link's `experiment.json` and `it28_dynamics.txt`; `params/` for the two shipped links (repeated files stored once, see `COPIES.tsv`) |
| `training/ckpts/` | each link's starting checkpoint |
| `eval/` | `reproduce.sh` (fresh-checkout re-run), `risk_report.py` (risk read-out), `compare.py` (suite summary), the cluster read-out (`eval_rf.sh`), the risk suite, the terrains (`scenes/`), PR #27 evidence frames, raw `summary.csv` per run (`results/`) and the risk read-outs (`risk_film/`) |

**Re-create the risk cases:** `bash risk_fixes/eval/reproduce.sh <PR #22 checkout> <out dir> risk risk_real` writes a video
per case and the risk table. [`RISK_REGISTER.md`](RISK_REGISTER.md#see-and-re-create-each-risk) maps every risk to its
case and timestamp. The generated terrains the suites need are in `eval/scenes/`, and the PR #27 frame strips are in
`eval/evidence/pr27/`.

Rebuild and check:

```bash
mkdir -p /tmp/pr27 && git show ffae78d:submission/final.pt > /tmp/pr27/policy.pt   # PR #27's final.pt
python -I risk_fixes/build/swap.py /tmp/pr27 /tmp/out \
  --sprint submission/final_weights_sprint.pt --baseline submission/final_weights.pt
# /tmp/out/policy.pt has the same tensors as submission/final.pt (bytes differ only in TorchScript's save id)
python -I scripts/export_final.py --check submission/final.pt
```

The same `final.pt` also rebuilds from its 12 networks with `python -I policy/build.py /tmp/out --check
submission/final.pt` (see [`policy/README.md`](../policy/README.md)).

Launch an arm (cluster; paths as on the cluster, with this folder's files at `iterations/riskfix/` and the task files
at `iterations/stride_control/`):

```bash
STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh rf4_b6     # one 1 h training link + a chained read-out
```

`launch_rf.sh` queues the training link before the read-out. If the read-out submission is refused (queued-job cap),
the training link is already queued: do not simply re-run the launcher.

Back-test a package (PR #22 checkout at `pr22/`, packages in `evals/pkgs/<name>/`):

```bash
bash risk_fixes/eval/eval_rf.sh "<tag>@<sprint run:N|->/<baseline run:N|->" "real hard ideal risk risk_real" [seed]
# -> evals/runs/<tag>__<suite>[_s<seed>]/summary.csv (the ones behind the model card are in risk_fixes/eval/results/)
python3 -I risk_fixes/eval/compare.py pr27_ffae78d rfc_s3b6              # one line per package from risk_fixes/eval/results/
```
