# iterations: training code of the slow net's chain, one folder per experiment

Folder names are the experiment numbers they were trained under (`it10_heading`, `it16_sprint`, ...). They cannot be
renamed: every saved `params/env.yaml` names its reward and task code by this path (for example
`iterations.it9_straight.rewards.heading_hold_long`), and the training trees (`slow_net/*/TREE.sha256`) list them.
This table says what each one is. Each experiment builds on the one named in its line.

| folder | what it is |
|---|---|
| `it1_leg_unlock/` | lets the legs move (reward and curriculum) instead of rolling on locked legs |
| `it3_symmetry_yaw/` | left/right mirror symmetry and yaw control at speed |
| `it6_trot/` | a scripted trot "teacher" that emits policy actions, for distillation |
| `it7_legs_robust/` | a straight, soft-landing leg gait, from the legs-only model `legs_v5lim` |
| `it9_straight/` | stops `legs_v5lim` from circling; its `rewards.py` (`heading_hold_long`, `wheel_clearance`) is used by every later stage |
| `it10_heading/` | heading hold, real wheels and wheel assist (it10, it11, it13); `make_submission.py` exports a checkpoint with its heading features |
| `it14_hwlimits/` | hardware-limit fine-tune of it11_b model 600 |
| `it15_cat/` | CaT calf constraint on it11_b model 600 |
| `it16_sprint/` | sprint start, anchor to the parent and wheel pre-spin, on it11_b model 600 |
| `it17_fastcap/` | it16's environment plus full-stick rules: progress cap below full stick, bounce scale, sprint share |
| `it20_cheetah/` | it17's environment plus a gait clock, a bound reference, pair contact and launch speed |
| `it22_track/` | it20's environment plus two optional command-tracking terms (off unless their weight is set) |
| `xterra_baseline_package/scenes/` | three scenes the backtester's examples use (bump strips 6 and 10 cm, a pavement plane) |

Single modules, added to any stage by a switch:

| file | what it is |
|---|---|
| `hard_conditions.py` | the conditions the backtester found failures in (weak motors, low grip, heavy payloads, side collisions), as a training add-on |
| `self_clearance.py` | 1.5 cm self-clearance between robot parts, as a penalty; `check_self_clearance.py` checks it against MuJoCo |
| `knee_margin.py` | a calf-only knee-fold margin penalty, off unless `XTK_W` is set (tried, not used by the final policy) |
| `sim_dt.py` | finer training physics (`XT_SIM_DT`) |
| `eval_ckpt.py` | speed table for a checkpoint in any registered training environment |
| `train.py` | `python iterations/train.py <folder> ...` registers that folder's task and runs the trainer |
| `TEAM_BACKTEST_PROTOCOL.md` | how candidates were back-tested before the arena |

Stride v3's training code is in `stride_v3/iterations/stride_control/`. The motor-curve sprint (PR #27) and the risk
fixes (PR #31) trained with their own copy, `motor_curve_sprint/training/iterations/` (Stride's task plus the
measured-curve, surface and risk knobs, and a `self_clearance.py` with the same-side gap term `XTC_W_SS`).
