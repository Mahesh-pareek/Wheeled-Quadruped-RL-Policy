# initial_iterations: the first training experiments

The first experiments of this project, one folder per iteration. Later stages (the gallop chain, the slow nets, the
wheel-limit rounds) still train with their reward and environment code, so it is kept here. Each folder holds only the
training code an iteration's later users load (`env_cfg.py`, `rewards.py`, `register.py`, `rl.py`, ...).

**The old name `iterations`.** Saved `params/env.yaml` files and this code itself name these modules
`iterations.<folder>.<module>` (for example `iterations.it9_straight.rewards.heading_hold_long`, in about 500 places).
`iterations.py` at the repo root maps that name here, to the same module objects, so recorded settings load unchanged and
nothing in this folder needed editing.

## Iterations
Uses: how many saved `env.yaml` files name the folder's code.

| folder | parent | the one change | what later stages use | key result |
|---|---|---|---|---|
| `it1_leg_unlock/` | the rolling baseline (`baseline_v2`) | speed-gated penalties, stride air-time reward and a speed-frontier curriculum, to lift the 3.2 m/s rolling ceiling | its PPO runner `rl.py`, which it3's builds on | led to the mirror loss and yaw work of it3 |
| `it3_symmetry_yaw/` | it1 | mirror-symmetry loss (coefficient 0.5) and yaw commands to ±1.5 rad/s | `symmetry.py` (exact left/right mirror of observation and action) and its runner; 41 uses | the mirror is an exact involution; later iterations keep the loss |
| `it7_legs_robust/` | legs-only `legs_v5lim` model 3999 | the legs-only gait moved into the wheeled environment with speed-gated terms | `rewards.py` (`yaw_rate_error`); 37 uses | the environment change made the gait fall (fall rate 0.9998 after 300 iterations), so it9 stayed in the donor's own environment |
| `it9_straight/` | `legs_v5lim` model 3999; its original environment is in `it9_straight/donor_env/` | stop the legs-only gait from circling: integrated heading penalty, stride-averaged yaw-rate error, more straight commands | `rewards.py` (`heading_hold_long`, `wheel_clearance`), used by every later stage; 75 uses | yaw bias +0.137 → −0.007 rad/s on the 10 worst circling cases |
| `it10_heading/` | it9_e model 1499 | heading integrator in the observation, the real wheel (armature 0.01), wheel assist, lateral-collision terms (runs it10, it11, it13) | the heading-feature environment and runner, `make_submission.py` (export with heading features), `pad_ckpt.py`, `seed_feat.py`; 78 uses | it11_b model 600: 18.16 s top-speed 100 m dash, the base of it14-it16 |
| `it14_hwlimits/` | it11_b model 600 | calf-speed and knee-stop shoulders, wheel-demand terms, zero-command stance | its environment and rewards, which it16 builds on; 31 uses | calf overspeed cut, but 2.4-5.2 s lost on the dash |
| `it15_cat/` | it11_b model 600 | constraints as terminations (CaT) on calf overspeed and knee travel instead of rewards | `cat.py`: it16's runner is built on its `CatRunner` (CaT off with `XT15_ENABLED=0`) | changed the gait to a compact rolling one at 5.1 m/s |
| `it16_sprint/` | it11_b model 600 | sprint-from-standing lane, anchor to the parent, wheel pre-spin, learning rate 1e-4 | `rl_cfg` and `SprintRunner`, used by it17, it20 and every chain stage after it; 19 uses | the reference for it17's full-stick rules |
| `it17_fastcap/` | it16's environment | full-stick rules: progress cap below full stick, bounce scale, sprint share | the environment of the chain driver's `it17_a` stage (gallop stages 08-19); 168 uses, the most of all | the environment the gallop chain trained in from stage 08 on |
| `it20_cheetah/` | it17's environment | gait clock, bound reference, pair contact and launch speed | its task registration, which the chain driver and the slow-net settings name | kept because saved settings name it |
| `it22_track/` | it17's rewards | two command-tracking terms (absolute velocity error), off unless their weight is set | `rewards.py`, which `hard_conditions.py` imports; 70 uses | tracking terms for later fine-tunes |

## Shared modules (top level)
Each is switched on by environment knobs and is a no-op otherwise. Uses: files that import or name it.

| file | what it switches on | uses |
|---|---|---|
| `hard_conditions.py` | the conditions the back-tester found failures in (weak motors, low grip, heavy corner payloads, side collisions) as a training add-on (`HARD=1`, `XTH_*`) | 72 |
| `self_clearance.py` | a 1.5 cm self-clearance penalty between robot parts | 72 |
| `motor_limits.py` | penalties for torque past the motor curve, joints near their stops and joints near no-load speed (`MOTOR=1`, `XTM_*`) | 28 |
| `gallop_terms.py` | the gallop terms (pair similarity, gallop gap) and the yaw fix, for every gallop-chain stage (`GALLOP=1`, `XTG_*`) | 27 |
| `sim_dt.py` | finer training physics (`XT_DT`, e.g. 2.5 ms with decimation 8) | 20 |
| `stiff_knee.py` | swing the leg from the thigh instead of the calf (gallop stage 07, `XTS_*`) | 20 |

## Training
`train.py` is the entry point: it registers an iteration's task and runs the trainer.

```bash
python initial_iterations/train.py <folder> --task <task id> --num_envs 4096 --max_iterations <n> --headless
# e.g. python initial_iterations/train.py it9_straight --task xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1 \
#        --warm_start <legs_v5lim model_3999.pt> --num_envs 4096 --max_iterations 1500 --headless
```
The chain stages run it through `scripts/chain/chain_stage.sh`, which sets the knobs of each stage.

## The it9 donor
it9 starts from `legs_v5lim` model 3999, a legs-only model trained in an older, locked-wheel environment.
`it9_straight/donor_env/` is that environment's code (`register.py`, `speed_curriculum.py`, `acs_command.py`,
`yaw_rewards.py`), unchanged, so it9 trains the donor in its own environment. It is the one copy in the repository; the
other trees that need it list it in the root `COPIES.tsv`.

## Adding an iteration
1. A folder `itNN_<what>/` with an `__init__.py` and the files it needs: `env_cfg.py` (the environment), `rewards.py`,
   `register.py` (registers the task with `register_mjlab_task`), and `rl.py` if it has its own runner. Tests, if any, go
   in the same folder.
2. Make every new term or switch an environment knob that is off by default, so earlier stages keep training unchanged.
3. Train it with `python initial_iterations/train.py itNN_<what> --task <its task id> ...`.
4. Add its row to the table above: parent, the one change, what later stages use, key result.
