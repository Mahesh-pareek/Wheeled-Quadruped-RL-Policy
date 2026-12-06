# DHAV-1W high-speed locomotion: the team's submission

A blind locomotion policy for the DHAV-1W wheeled quadruped (xTerra Robotics' high-speed challenge). The policy is
`submission/final.pt` (TorchScript, in the starter code's submission layout), version 10 of the
team's speed-bands policy: several trained networks, each driving the speed band it is best at, joined by switching
rules with no trained weights.

| forward command | network that drives |
|---|---|
| below 2.8 m/s | the slow networks: a rolling net, and a shove-recovery net while the gyro reports a shove |
| 2.8-6.5 m/s | one network that trots at low speed and gallops from about 6 m/s |
| above 6.5 m/s, reverse, pose | Stride's branch: robust and sprint experts, recovery net, grip classifiers |

Every network keeps on-ground wheel speed at or below 35 rad/s (wheel targets clipped to ±33 rad/s), and a torque backstop
keeps the leg torques inside the measured actuator curve. What the policy does and cannot do, with its test results:
[`submission/MODEL_CARD.md`](submission/MODEL_CARD.md).

## Where to start

- **Use it:** `submission/final.pt` with `submission/deploy.yaml`.
- **Check it:** `python scripts/export_final.py --check submission/final.pt` (loads as TorchScript, 360 observations -> 16 actions).
- **Rebuild it from its parts:** `python -I final_policy/build.py /tmp/out --check submission/final.pt` (prints the largest action
  difference from the shipped file: 0). How it is put together: [`final_policy/README.md`](final_policy/README.md).
- **Find anything else:** [`NAVIGATING_ACROSS_REPOSITORY.md`](NAVIGATING_ACROSS_REPOSITORY.md) lists every folder, where
  each network was trained, the lineages and the old run names.

## Folders

| path | what it is |
|---|---|
| `final_policy/` | the policy's networks (`nets/`), switching rules, settings and build |
| `trot_gallop_chain/` | training of the middle-band trot-gallop network |
| `gallop_chain/` | training of the 3-6.5 m/s gallop (now Stride's nominal network) |
| `wheel_limit_chain/` | the wheel-speed-limit fine-tunes of the gallop, slow and Stride networks |
| `multi_net_policy_training/` | training of the slow networks, Stride v3, the robust and sprint networks and the tilt estimator |
| `initial_iterations/` | the first training experiments, whose code later stages still use |
| `testers/`, `drivelab_simulator/`, `docs/testing/` | the back-tester, a latency tester, the DriveLab test bench and the testing documents |
| `logs/training/` | training logs (TensorBoard event files and console output) |
| `report/`, `presentation/` | the technical report (`report/<team_code>_technical_report.pdf`) and the novelty presentation (`presentation/<team_code>_novelty_presentation.pdf`), as the end-term guidelines name them |
| `submission/`, `scripts/`, `xterra_loco/` | the starter code's submission layout, scripts and robot model |

## Setup

As in the starter code (Python 3.12, mjlab, MuJoCo, PyTorch):

```bash
pip install -e .
pip install -r requirements.txt   # install torch from the PyTorch index for your CUDA version
```

The starter code's
own README, with the submission contract, setup, training and evaluation guidance, is kept as
[`docs/starter_code_README.md`](docs/starter_code_README.md); the problem statement is `xTerra Robotics.pdf`.

Some files are stored once and listed in `COPIES.tsv` / `NEAR_COPIES.tsv`; `bash scripts/restore_copies.sh [folder]`
puts them back (see `NAVIGATING_ACROSS_REPOSITORY.md`).
