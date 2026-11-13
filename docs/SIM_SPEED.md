# Simulation speed vs realism: measurements

Measured on 2026-11-14 on one machine: i7-14700HX (28 threads), RTX 4060 Laptop 8 GB,
MuJoCo 3.10.0, mujoco-warp 3.10.0.3, mjlab 1.5.3. The policy throughout is the F2 router,
`submission/final.pt`. Laptop GPU clocks vary by a few percent, so every training number
below was repeated, and the repeats agree to within 0.1%.

## The short answer

**No engine to switch to.**

- FRAX is a JAX kinematics and dynamics library with no contact or friction solver. Even
  without contact, its forward dynamics is no faster than MuJoCo's: 8.5-12 µs vs 8.2 µs per
  env on CPU.
- MJX, MuJoCo's JAX backend, has no heightfield-vs-cylinder collision, which our wheels on
  terrain need, and rejects condim-1 geoms under elliptic cones.
- MuJoCo Warp, which mjlab already trains on, is the GPU engine to keep.

**The wins are in how MuJoCo is run**, below. Several settings that look like free speed
measurably change the physics on this robot and are listed under "don't".

## Backtester (CPU)

| Change | Result |
|---|---|
| `--workers N` (**default: half the logical CPUs**) | 16 eight-second cases: **107 s to 9 s** with 8 workers, identical results |
| Vectorised per-step telemetry | 19 cases at the organisers' physics: 59 s to 46 s, bit-identical |
| `--solver cg` | Physics about 1.9x faster per step; results within 0.7% of Newton at the organisers' 0.5 ms / 100 iterations; little wall-time gain. **Not the default** |

What an 8 s case at 0.5 ms (16,000 physics steps) costs after these changes:

| Part | Time |
|---|---|
| `mj_step` | 3.2 s |
| Mission telemetry | 2.7 s (was 4.2 s) |
| Contact and analytics probes | about 1 s |
| Startup | about 1.5 s |

Inside `mj_step`, about 78% of the time is the constraint solver, driven by the condim-6
elliptic wheel contacts.

## Training (mjlab on the GPU, task `...-HighSpeed-Dhav1w-Phase1`)

Steps/s are environment steps per second from `scripts/mjlab/train.py` over 12 iterations,
averaged over the last 5.

| Setting | 2048 envs | 4096 envs |
|---|---|---|
| Task as configured (implicitfast 5 ms, impratio 10, Newton 10/20 iterations) | 37.8k | 43.8k |
| `--impratio 100` (the organisers' value) | 35.0k (-7%) | |
| `--solver cg` | 40.1k (+6%), **but wrong physics** (see below) | |
| `--impratio 100 --solver cg` | 39.8k | 46.3k |
| `--sim_dt 0.0025 --decimation 8 --impratio 100` | 24.0k (-37%) | |

**CG at training's 10 iterations does not converge.** These are CPU MuJoCo runs at training
physics (implicitfast, 5 ms, impratio 100), 19 router cases, compared with Newton at 100
iterations:

| Solver / iterations | Best-2 s speed error (mean / max) | Energy error (mean / max) |
|---|---|---|
| Newton 10/20 (training today) | 3.5% / 27% | 2.8% / 24% |
| CG 10/20 | 32% / 128% | 174% / 568% |
| CG 100/50 | 1.6% / 12% | 2.0% / 30% |

Under the organisers' physics (RK4, 0.5 ms, 100 iterations) CG and Newton agree to within
0.7%. The 10-iteration budget is what breaks CG.

**Training physics is the sensitive one.** The same 8.5 m/s dash reaches a best-2 s speed of
7.05, 8.49, 7.18 or 7.92 m/s depending on solver and iteration count at implicitfast 5 ms. At
RK4 its speed converges across 5 / 2.5 / 0.5 ms (8.72 / 8.60 / 8.50 m/s at cmd 8.5 on the
corrected flat floor, see `backtester.convergence`; the cmd-9 dash's progress still moves 0.81
vs 0.89 between 5 and 0.5 ms). Fast
gaits trained at 5 ms implicitfast are learning against a solver-dependent world.

## mjlab's own overhead (profiled)

`scripts/mjlab/check_light_forward.py` and a per-stage timer around `ManagerBasedRlEnv.step`
(4096 envs, GPU-synchronised, so the shares are approximate):

| Stage per env step | Before | After |
|---|---|---|
| Physics (4 substeps) | 45.1 ms (60%) | 45.2 ms (72%) |
| `sim.forward` after the decimation loop | **10.8 ms (14%)** | **0.45 ms** |
| Rewards (25 terms) | 5.5 ms | 4.8 ms |
| Raycast sensing (187-ray height scan + foot scans) | 3.8 ms | 3.7 ms |
| Scene writes | 2.6 ms | 2.6 ms |
| Observations | 2.5 ms | 2.0 ms |
| Commands | 1.8 ms | 1.6 ms |
| Env steps/s | 49.8k | **64.8k (+30%)** |

**The fix: a light refresh** (`xterra_loco/mjlab/sim_speed.py`, on by default).

- **What mjlab did.** It refreshed derived quantities with a **full** forward pass: collision,
  constraints and the constraint solve, about as costly as a whole physics substep. Only
  positions, velocities and position/velocity sensors are read afterwards.
- **What it does now.** The refresh runs kinematics, COM velocity and position/velocity sensors
  only.
- **Observations.** On a real post-step state all 20 observation terms are **bit-identical** to
  the full forward. Without any refresh, gyro, gravity, base velocity and height scan differ.
- **Physics.** The solver warm start is written inside `mj_step`, so the trajectory is unchanged.
  The 12-iteration learning curves match within run-to-run noise.
- **Escape hatch.** `XT_SIM_FORWARD=full` restores mjlab's behaviour.

**Knobs tried with no gain:**

- `ls_parallel`: 64.5k steps/s
- `nxn` broadphase: 64.6k
- `sap_tile` broadphase: 59.8k, worse
- `contact_sensor_maxmatch` 32: 64.5k

## Defaults now (training)

| | Before | Now |
|---|---|---|
| `impratio` (`env_cfgs.py`) | 10 | 100, the organisers' value |
| Envs (`scripts/train_hs_dhav1w.sh`) | 1536 | 4096 |
| Post-step refresh | full forward | light |
| **Training steps/s, PPO included** | **33.2k** | **45.5k (+37%)** |

These are two runs each, agreeing within 1.4%. The light refresh alone is worth +17% at 4096
envs (45.5k vs 38.9k).

## What to do

| | Change | Cost | Why |
|---|---|---|---|
| Done (default) | 4096 envs | none (+16% throughput) | The GPU is not saturated at 2048 |
| Done (default) | impratio 100 | -7% | Matches the organisers' evaluator; Stride already trains at 100. Use `--impratio 10` to reproduce older runs |
| Done (default) | Light post-step refresh | none (+17-30%) | Bit-identical observations; `XT_SIM_FORWARD=full` to compare |
| Consider | `--sim_dt 0.0025 --decimation 8` for the last fine-tune | -37% | Moves training physics toward the converged answer. `train.py` now rescales the actuator delay so it stays 5-20 ms |
| Consider | `--solver_iterations 20+` | not yet measured on the GPU | Newton 10 is 3.5% off on average, up to 27% |
| Don't | `--solver cg` at 10 iterations | | Physics is wrong |
| Don't | condim 3 wheels, pyramidal cones, iterations 4, ls_iterations 5 | | Measured 13-90 mm trajectory error, about 30% distance error, or NaN |
| Don't bother | Self-collision off, smaller ccd, smaller njmax / nconmax | | Each 0-3% |

**Next lever, not yet measured:** mjlab's non-physics work. Collection takes about 1.1 s per
iteration, while physics-only MuJoCo Warp runs about 71k steps/s on a heightfield. So roughly
45% of collection is sensors (the 187-ray height scan and contact sensors), observations and
rewards.

## Reproduce

- Backtester: `python -m backtester ... --workers N [--solver cg --solver-iterations 10 --ls-iterations 20]`
- Training: `python scripts/mjlab/train.py --task xTerra-Mjlab-Velocity-HighSpeed-Dhav1w-Phase1 --num_envs 4096 --max_iterations 12 --impratio 100 [--solver cg --solver_iterations N --sim_dt 0.0025 --decimation 8]`
- Timestep convergence: `python -m backtester.convergence --policy ... --suite arena/levels/spd_flat.suite.json --out ...`
