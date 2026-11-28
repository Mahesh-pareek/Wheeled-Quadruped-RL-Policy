# iterations: training code, one folder per experiment

Folder names are the experiment numbers they were trained under (`it10_heading`, `it16_sprint`, ...). They cannot be
renamed: every saved `params/env.yaml` names its reward and task code by this path (for example
`iterations.it9_straight.rewards.heading_hold_long`), and the training trees and `code.patch` files refer to them.
This table says what each one is. Each experiment builds on the one named in its line.

| folder | what it is |
|---|---|
| `it1_leg_unlock/` | lets the legs move (reward and curriculum) instead of rolling on locked legs |
| `it3_symmetry_yaw/` | left/right mirror symmetry and yaw control at speed |
| `it6_trot/` | a scripted trot "teacher" that emits policy actions, for distillation |
| `it7_legs_robust/` | a straight, soft-landing leg gait, from the legs-only model `legs_v5lim`. Later stages use only its `rewards.py`; its own environment builds on `it5_robust_efficient` and `it6_trot/rewards.py`, which are not in this repository, so `train.py it7_legs_robust` stops with a message saying so |
| `it9_straight/` | stops `legs_v5lim` from circling; its `rewards.py` (`heading_hold_long`, `wheel_clearance`) is used by every later stage |
| `it10_heading/` | heading hold, real wheels and wheel assist (it10, it11, it13); `make_submission.py` exports a checkpoint with its heading features |
| `it14_hwlimits/` | hardware-limit fine-tune of it11_b model 600 |
| `it15_cat/` | CaT calf constraint on it11_b model 600; `it16_sprint`'s runner is built on its `CatRunner` (CaT off with `XT15_ENABLED=0`), so every stage from gallop stage 06 on needs it |
| `it16_sprint/` | sprint start, anchor to the parent and wheel pre-spin, on it11_b model 600 |
| `it17_fastcap/` | it16's environment plus full-stick rules: progress cap below full stick, bounce scale, sprint share |
| `it20_cheetah/` | it17's environment plus a gait clock, a bound reference, pair contact and launch speed |
| `it22_track/` | it20's environment plus two optional command-tracking terms (off unless their weight is set) |

Single modules, added to any stage by a switch:

| file | what it is |
|---|---|
| `hard_conditions.py` | the conditions the backtester found failures in (weak motors, low grip, heavy payloads, side collisions), as a training add-on |
| `gallop_terms.py` | the gallop terms (pair similarity, gallop gap) and the yaw fix, for every gallop-chain stage |
| `motor_limits.py` | penalties for torque past the motor curve, joints near their stops and joints near no-load speed |
| `stiff_knee.py` | swing the leg from the thigh instead of the calf (gallop stage 07) |
| `self_clearance.py` | 1.5 cm self-clearance between robot parts, as a penalty; `check_self_clearance.py` checks it against MuJoCo |
| `sim_dt.py` | finer training physics (`XT_DT`) |
| `eval_ckpt.py` | speed table for a checkpoint in any registered training environment |
| `train.py` | `python iterations/train.py <folder> ...` registers that folder's task and runs the trainer |
