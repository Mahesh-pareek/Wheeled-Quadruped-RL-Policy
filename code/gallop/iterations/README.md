# iterations: training code, one folder per experiment

Folder names are the experiment numbers they were trained under (`it10_heading`, `it16_sprint`, ...). They cannot be
renamed: every saved `params/env.yaml` names its reward and task code by this path (for example
`iterations.it9_straight.rewards.heading_hold_long`), and the training trees and `code.patch` files refer to them.
This table says what each one is. Each experiment builds on the one named in its line.

Only the files the recorded training stages and exports load are kept (traced from `scripts/chain/chain_stage.sh`, the
export scripts and every function the saved `params/env.yaml` files name). The experiments' development tools were
removed: the `check_*.py` gates, `it16_sprint/eval_loop.py` and its `eval_suite.json` files, `it15_cat/monitor.py` and
`test_cat.py`, `it7_legs_robust/convert_donor.py`, `eval_ckpt.py`, `check_self_clearance.py`, the trot teacher
(`it6_trot/`), and the environments and task registrations of the experiments no stage trains (it1, it3, it7, it14,
it15, it22). The experiment READMEs still describe them and keep their results.

| folder | what it is |
|---|---|
| `it1_leg_unlock/` | lets the legs move instead of rolling on locked legs; kept: its runner (`rl.py`), which it3's builds on |
| `it3_symmetry_yaw/` | left/right mirror symmetry and yaw control at speed; kept: `symmetry.py` and the runner `rl.py` |
| `it7_legs_robust/` | a straight, soft-landing leg gait, from the legs-only model `legs_v5lim`; kept: `rewards.py` (`yaw_rate_error`, used by later stages) |
| `it9_straight/` | stops `legs_v5lim` from circling; its `rewards.py` (`heading_hold_long`, `wheel_clearance`) is used by every later stage |
| `it10_heading/` | heading hold, real wheels and wheel assist (it10, it11, it13); `make_submission.py` exports a checkpoint with its heading features |
| `it14_hwlimits/` | hardware-limit fine-tune of it11_b model 600; kept: its environment and rewards, which it16 builds on |
| `it15_cat/` | CaT calf constraint on it11_b model 600; kept: `cat.py`, because `it16_sprint`'s runner is built on its `CatRunner` (CaT off with `XT15_ENABLED=0`) |
| `it16_sprint/` | sprint start, anchor to the parent and wheel pre-spin, on it11_b model 600 |
| `it17_fastcap/` | it16's environment plus full-stick rules: progress cap below full stick, bounce scale, sprint share |
| `it20_cheetah/` | it17's environment plus a gait clock, a bound reference, pair contact and launch speed |
| `it22_track/` | two optional command-tracking terms (off unless their weight is set); kept: `rewards.py`, which `hard_conditions.py` imports |

Single modules, added to any stage by a switch:

| file | what it is |
|---|---|
| `hard_conditions.py` | the conditions the backtester found failures in (weak motors, low grip, heavy payloads, side collisions), as a training add-on |
| `gallop_terms.py` | the gallop terms (pair similarity, gallop gap) and the yaw fix, for every gallop-chain stage |
| `motor_limits.py` | penalties for torque past the motor curve, joints near their stops and joints near no-load speed |
| `stiff_knee.py` | swing the leg from the thigh instead of the calf (gallop stage 07) |
| `self_clearance.py` | 1.5 cm self-clearance between robot parts, as a penalty |
| `sim_dt.py` | finer training physics (`XT_DT`) |
| `train.py` | `python iterations/train.py <folder> ...` registers that folder's task and runs the trainer |
