# Backtester — historical evaluation code

This folder preserves the evaluation code used during Stride v3 development.
It runs a trained policy in MuJoCo (the robot simulator) and records how the
robot performs in repeatable test cases.

## 01 — What each file does

| File | Purpose |
|---|---|
| [runner.py](runner.py) | Reads the test cases, launches the simulator for each case and collects the results. |
| [telemetry.py](telemetry.py) | Measures movement during simulation: speed, tracking error, sideways drift, falls, self-contact and mechanical energy. Records safety and task outcomes. |
| [test_framework.py](test_framework.py) | Checks that the evaluator itself works, including repeatable random seeds, finish detection and fall thresholds. These are framework checks, not policy performance results. |

## 02 — How a test flows

**Saved policy + deployment settings + test cases + robot scene
→ runner → simulator and measurements → reports.**

Test cases specify commands and conditions such as terrain, payloads and pushes.
They are inputs to this code. Results go to a separate output directory:
`summary.csv` and `summary.md` give the overview; per-case records explain what
happened. Videos are optional.

## 03 — Why this is only part of the backtester

Stride's training tree preserves added or changed files from the original
repository. This folder contains that partial copy, not a complete installation.
The rest of the backtester package, shared simulator and scene assets are needed
to run it. Use a separate checkout of the original release for historical
reproduction; the complete setup and commands are linked under **EXTRA INFO**.

## 04 — Which evaluator to use now

Use [PR #22's realism backtester](https://github.com/platipusperry13/xterra-central/pull/22)
for new policy comparisons. Enable the agreed sensing and delay options explicitly;
they are off by default. Keep ideal, realistic and hard results separate.
This historical copy documents earlier tests; its defaults differ from PR #22.

Return to the [Stride folder guide](../README.md) for training history and the
current policy location.

# EXTRA INFO

- **Full historical manual:** [installation, commands and output formats](https://github.com/platipusperry13/xterra-central/blob/d38256b3101e325fb989ae473565c5151772f811/backtester/README.md).
  This preserves the original detailed guide at release commit
  `d38256b3101e325fb989ae473565c5151772f811` (`stride-control/version-3`).
  Run its commands from that complete checkout's repository root.
- **Package dependencies:** imports use `backtester.*`. The runner expects
  `scripts/sim2sim_mujoco_dhav1w.py` at the repository root; the tests also use
  shared scene helpers. The package entry point, scenario module and suites are
  inherited from the original repository. Keeping the name `backtester/`
  preserves these import paths and the original directory layout.
- **Historical defaults:** 5 ms physics, `impratio=10`, and a 20 ms policy
  interval unless overridden. The runner's default output location is
  `results/backtester/<UTC run id>/` in the complete historical checkout.
- **Required realism baseline:** branch `backtester/version-3`, commit
  [`4cca37f2af62af951bae3a9d9590dd941a06e661`](https://github.com/platipusperry13/xterra-central/tree/4cca37f2af62af951bae3a9d9590dd941a06e661).
  Match physics, sensing, delay and motor settings when comparing policies.
