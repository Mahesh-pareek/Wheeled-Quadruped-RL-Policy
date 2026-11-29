# motor_curve_sprint (run name stride-hwfaith, PR #27): a sprint that stays safe on the measured motors

Everything PR #27's `submission/` was built from. Algorithm, numbers and limitations: [`submission/MODEL_CARD.md`](../submission/MODEL_CARD.md).
Assumptions about the hardware, and where training and the back-tester stand on each: [`HARDWARE_ASSUMPTIONS.md`](HARDWARE_ASSUMPTIONS.md).

| Folder | What |
|---|---|
| `training/iterations/` | the changed task files (overlay on PR #17's `stride_v3/iterations/`), the it28 runner, `self_clearance.py` |
| `training/hpc/` | PBS chunk script, container wrapper, the launchers of the 4 links |
| `training/runs/` | each link's `experiment.json`, `params/` and source snapshot |
| `training/ckpts/` | the warm start and each link's starting checkpoint |
| `eval/` | back-test driver (PR #22's back-tester), suites, read-out script, raw `summary.csv` |

Rebuild and check: PR #27's `final.pt` is PR #17's tree with this sprint actor, the gate open and the command ramp. That
tree is now written out in [`policy/`](../policy/README.md) (`blocks.py` holds the ramp as `CommandRamp`). PR #31 later
replaced the sprint and the nominal actor, so `policy/nets/` holds PR #31's; `python -I policy/build.py /tmp/out --check
submission/final.pt` rebuilds the current `final.pt`.

Back-test (PR #22 checkout at `pr22/`, packages under `evals/pkgs/<name>/{policy.pt,deploy.yaml,agent.yaml}`):

```bash
bash motor_curve_sprint/eval/eval_inner2.sh "pkg:<name>" "look real real_p50 ideal" 42
python motor_curve_sprint/eval/summ.py evals/runs <name>
```
