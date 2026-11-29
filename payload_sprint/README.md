# Submission package: H2p1r3

`final.pt` is one TorchScript policy for DHAV-Hy. It takes a (1, 360) float32 observation and returns 16 actions every
20 ms: 12 leg position targets and 4 wheel velocity targets. It is proprioceptive only (joint states, IMU, command
history) and loads with `torch.jit.load`, with no project code.

It is PR #28's stability tree (P5) with PR #35's sprint network fine-tuned on 0–10 kg payloads and the sprint gate
opened. On the team's 21-case realistic suite it is safe in 252 of 252 runs (6 seeds × 2 sensing presets), averages
5.4–5.7 m/s (P5: 4.8–5.0) and runs the flat 100 m in 16.6 s with seed 42 (P5: 19.5 s).

| Need | Where |
|---|---|
| What the policy is, block by block | `architecture/FINAL_ARCHITECTURE.md` |
| Rebuild `final.pt`, retrain the sprint, re-run every number | `RECONSTRUCTION_PROCEDURE.md` |
| Training code, configs, curves, logs, checkpoints | `training/` |
| Evaluation script, suites, scenes, results | `eval/` |

Quick checks:

```bash
python -I policy/build.py /tmp/final-build                        # rebuild; must report max_action_difference 0.0
bash eval/run_eval.sh <back-tester> . real real 42 /tmp/ev/run    # 21-case suite, realistic sensing, seed 42
```

Setup: Python 3.12 with torch 2.13.0 and PyYAML. Evaluation also needs MuJoCo 3.10.0 and the back-tester set up as in
`RECONSTRUCTION_PROCEDURE.md` part E1.
