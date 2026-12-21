# Outdoor terrain robustness suites

Generate a tiered scenario suite from the repository root:

```bash
python -m backtester.terrain_suite --tier smoke --split tune
python -m backtester.terrain_suite --tier regression --split tune
python -m backtester.terrain_suite --tier regression --split holdout
python -m backtester.terrain_suite --tier visual --split tune
```

Run the broad fixed suite once per case, or use seeded randomized trials for
robustness. Keep the same policy, split, seed, mode, and trial count when
comparing checkpoints:

```bash
python -m backtester --policy submission/final.pt --suite backtester/examples/terrain_regression_tune.json --mode nominal --seed 42 --out results/backtester/terrain-regression
python -m backtester --policy submission/final.pt --suite backtester/examples/terrain_robustness_tune.json --mode robustness --trials 20 --seed 42 --out results/backtester/terrain-robustness
python -m backtester --policy submission/final.pt --suite backtester/examples/terrain_visual_tune.json --mode nominal --video --seed 42 --out results/backtester/terrain-visual
```

The regression tier covers pavement, wood decking, grass, dirt, gravel, sand,
mud, wet grass, wet marble, material transitions, grass slopes, uneven ground,
concave potholes, and stairs. The stress tier combines payload and reduced grip
on gravel, sand, mud, and wet grass, plus a 10 kg presentation-only payload
case. The visual tier generates transition rollouts for inspection. Holdout
uses separate rough-surface seeds from tune.

Each result is grouped by `terrain_family`. A rollout passes its terrain gate
only if mission success, instrumented safety, and terrain coverage all pass.
The default family threshold is a 90% pass rate; change
`terrain_gate_min_pass_rate` in suite JSON to set another explicit threshold.
Incomplete families remain `pending`. `metrics.json` includes pass counts and
Wilson 95% intervals, while `summary.md` and `summary.csv` retain the family
label and per-trial outcome.

Material parameters are explicit MuJoCo proxies: friction, contact solver
compliance, and (for selected surfaces) rounded roughness or board seams.
Catalog evidence is marked `engineering_proxy_uncalibrated`. Sand and mud do
not model granular sinkage or soil shear failure, wet marble is assigned an
uncalibrated low-friction value, and wet conditions do not model fluid
dynamics. Replace proxy ranges with measured surface/contact data before
treating these results as predictive of field performance. The default
backtester physics is the organisers' (`--physics organisers`: 0.5 ms, RK4,
`impratio=100`); `--physics`, `--sim-timestep` and `--impratio` override it. See
[`docs/testing/clarifs.md`](../../../docs/testing/clarifs.md) for the open simulator and challenge
questions.
