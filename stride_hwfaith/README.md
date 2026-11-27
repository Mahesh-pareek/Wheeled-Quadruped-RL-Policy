# stride-hwfaith: a sprint that stays safe on the measured motors

Everything this PR's `submission/` was built from. Algorithm, numbers and limitations: [`submission/MODEL_CARD.md`](../submission/MODEL_CARD.md).
Assumptions about the hardware, and where training and the back-tester stand on each: [`HARDWARE_ASSUMPTIONS.md`](HARDWARE_ASSUMPTIONS.md).

| Folder | What |
|---|---|
| `build/` | `build.py` rebuilds `submission/final.pt` from PR #17's `final.pt` and `final_weights.pt`; `ramp.py` is the command ramp |
| `training/iterations/` | the changed task files (overlay on PR #17's `stride_v3_training/iterations/`), the it28 runner, `self_clearance.py` |
| `training/hpc/` | PBS chunk script, container wrapper, the launchers of the 4 links |
| `training/runs/` | each link's `experiment.json`, `params/` and source snapshot |
| `training/ckpts/` | the warm start and each link's starting checkpoint |
| `eval/` | back-test driver (PR #22's back-tester), suites, read-out script, raw `summary.csv` |

Rebuild and check:

```bash
git show <PR #17 commit>:submission/final.pt > /tmp/pr17_final.pt     # the import commit on this branch
python -I stride_hwfaith/build/build.py /tmp/pr17_final.pt submission/final_weights.pt /tmp/out
# prints "restored inner vs PR #17: max abs action diff 0.0"; /tmp/out/final.pt acts exactly like submission/final.pt
# (the bytes differ only in TorchScript's per-save serialization id)
```

Back-test (PR #22 checkout at `pr22/`, packages under `evals/pkgs/<name>/{policy.pt,deploy.yaml,agent.yaml}`):

```bash
bash stride_hwfaith/eval/eval_inner2.sh "pkg:<name>" "look real real_p50 ideal" 42
python stride_hwfaith/eval/summ.py evals/runs <name>
```
