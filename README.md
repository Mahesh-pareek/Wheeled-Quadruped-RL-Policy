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
| `iterations/` | the first training experiments, whose code later stages still use |
| `testers/`, `drivelab_simulator/`, `docs/testing/` | the back-tester, a latency tester, the DriveLab test bench and the testing documents |
| `logs/training/` | training logs (TensorBoard event files and console output) |
| `report/`, `presentation/` | the technical report (`report/<team_code>_technical_report.pdf`) and the novelty presentation (`presentation/<team_code>_novelty_presentation.pdf`), as the end-term guidelines name them |
| `submission/`, `scripts/`, `xterra_loco/` | the starter code's submission layout, scripts and robot model |

## Setup

Tested with Python 3.12, mjlab 1.5.3, MuJoCo 3.10.0, rsl-rl-lib 5.4.0 and torch 2.13.0 (the versions in
`requirements.txt`):

```bash
conda create -n dhav -c conda-forge python=3.12 && conda activate dhav
pip install -e .
pip install -r requirements.txt   # install torch from the PyTorch index for your CUDA version
python -c "import mjlab, torch, mujoco, xterra_loco; print('ok')"
```

The DriveLab evaluation also needs `matplotlib scipy pillow imageio imageio-ffmpeg`. The starter code's own README, with
the submission contract, is kept as [`docs/starter_code_README.md`](docs/starter_code_README.md); the problem statement
is `xTerra Robotics.pdf`.

Some files are stored once and listed in `COPIES.tsv` / `NEAR_COPIES.tsv`; `bash scripts/restore_copies.sh [folder]`
puts them back (see `NAVIGATING_ACROSS_REPOSITORY.md`). `train.py` does this itself.

## Training

`train.py` trains every network behind `final.pt` in order, exports each one and builds `final.pt`. Run it from the
repository root; [`TRAINING.md`](TRAINING.md) has every option, the order and what each step reproduces exactly.

```bash
python train.py --list                      # every step, its status and its warm start
python -I train.py --dry-run                # checks the whole chain without training (no GPU needed)
python train.py                             # trains everything into ./train_out, then builds final.pt
python train.py --use-stored-checkpoints    # trains nothing: exports the stored checkpoints and builds final.pt
```

To rebuild `final.pt` from the stored networks alone and compare it with the shipped file (largest action difference 0):

```bash
python -I final_policy/build.py /tmp/out --check submission/final.pt
```

## Evaluation

All in simulation. Run from the repository root.

**Starter-code check** (command sweep on flat ground and terrain; output in `analysis/hs_dhav1w/`):

```bash
python scripts/export_final.py --check submission/final.pt
scripts/eval_hs_dhav1w.sh submission/final.pt
```

**Back-tester** (the robot's real sensing and motors; 21 cases × `real`/`hard` sensing × seeds 42 and 7 = 84 cases;
each run writes `summary.csv`, `summary.md` and `metrics.json` to the folder given last):

```bash
export REPO_ROOT=$PWD
for s in 42 7; do for p in real hard; do
  testers/backtester/scripts/run_realism.sh $PWD/submission $p $s real /tmp/bt_${p}_$s
done; done
testers/backtester/scripts/run_realism.sh $PWD/submission real 42 slope_push /tmp/bt_slope_push   # pushes on slopes
```

**Speed, cost of transport, pushes and payloads** (DriveLab evaluation; every policy gets the same cases and seeds;
each run writes `REPORT.html` and `metrics_all.json` to `drivelab_simulator/eval_runs/<time>_<test>_<size>_<name>/`):

```bash
python drivelab_simulator/evaluation/evaluate.py --list       # tests, run counts, time estimates
python drivelab_simulator/evaluation/evaluate.py dash         # 100 m dash on every terrain: time, top speed, path
python drivelab_simulator/evaluation/evaluate.py commands     # every command on flat, grass, gravel, ramps: speed reached, cost of transport
python drivelab_simulator/evaluation/evaluate.py pushes       # 150-300 N shoves for 0.1 s at 48 points
python drivelab_simulator/evaluation/evaluate.py payload      # no load, 5-12 kg rigid loads, water, a loose box, a sandbag
python drivelab_simulator/evaluation/evaluate.py full         # all short tests in one report
```

The full v8 Protocol 2 report of this build is in [`logs/test_reports/`](logs/test_reports/README.md).

## Low-latency run

Run `final.pt` through `submission/load_low_latency.py`. It loads the file with the settings below; without them the
same file misses the 20 ms step on a Pi 4B (see the table).

**Use it in the control loop:**

```python
import torch
from submission.load_low_latency import load    # or copy load_low_latency.py next to final.pt

policy = load("submission/final.pt")            # sets the runtime options, warms up, then resets
with torch.inference_mode():                    # keep every call inside inference_mode
    while running:                              # 50 Hz loop
        obs = read_observation()                # (1, 360) float32: the 6 x 60 observation history
        action = policy(obs)                    # (1, 16): 12 leg position targets, 4 wheel velocity targets
        send_action(action)
        if episode_restarts:                    # e.g. the robot is picked up and set down again
            policy.reset()                      # final.pt keeps state (filters, timers, latches)
```

`load()` is equivalent to:

```python
torch.backends.mkldnn.enabled = False           # 1. oneDNN off
torch.set_num_threads(1)                        # 2. one thread
policy = torch.jit.load(path, map_location="cpu").eval()
with torch.inference_mode():                    # 3. no gradient bookkeeping
    for _ in range(3):                          # 4. warm-up, then reset
        policy(torch.zeros(1, 360))
policy.reset()
```

**Why each setting is needed.** Every matrix in the tree is small (at most 1024 x 512), and each step runs many of
them in sequence, so per-call overheads dominate:

1. **oneDNN off:** oneDNN's set-up and memory reordering cost more than the arithmetic on matrices this small; torch's
   plain kernels are faster.
2. **One thread:** splitting a small matrix product across the Pi's four cores costs more in hand-off and
   synchronisation than it saves, and other processes on the robot then do not compete for the policy's core.
3. **`inference_mode`:** torch stops recording each operation for gradients, which the controller never needs.
4. **Warm-up and `reset()`:** TorchScript profiles and optimises the graph on its first calls (36 s and 45 s on the Pi
   for the first two), so the warm-up runs before the 50 Hz loop; `reset()` then clears the state the warm-up left.

These are process-wide runtime options, not part of the model, so the TorchScript file cannot carry them; that is why
they live in this runner. Pinning the process to one core (`taskset -c 3 python ...`) is optional; the timings below
used it.

Measured on a Raspberry Pi 4B with this `final.pt` (sha256 `140c0efd...`), torch 2.13.0 (CPU), through
`submission/load_low_latency.py`, pinned to one core, on a recorded flat run with speed changes, no thermal throttling:

| | p50 | p99 | max | calls over 20 ms |
|---|---|---|---|---|
| 3,000 calls back to back | 11.46 ms | 13.19 ms | 15.17 ms | 0 |
| 1,500 calls paced at 50 Hz | 11.58 ms | 14.17 ms | 15.20 ms | 0 |
| plain `torch.jit.load` + call, torch defaults, 3,000 back to back | 36.5 ms | 51.9 ms | 73.8 ms | all |
| plain, 1,500 paced at 50 Hz | 36.6 ms | 58.9 ms | 66.4 ms | all |

"Plain" means torch's defaults: four threads, oneDNN on, gradients enabled, no warm-up, no core pinning.

Use torch 2.13 (the version in `requirements.txt`) on the Pi. The same file on torch 2.1.2 took p50 39.3 ms, p99 44.6 ms,
with every call over the 20 ms budget. Actions on torch 2.13 and 2.15 are identical; against torch 2.1.2 they differ by
at most 0.0066 over 6,100 steps. The 8.6 ms in `testers/latency_tester/REPORT.md` is version 5's build.
