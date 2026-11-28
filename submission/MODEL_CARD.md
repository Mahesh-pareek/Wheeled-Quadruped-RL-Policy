# Model card: speed bands v2 (`final.pt`)

Speed bands v1 with three changes:

1. **The upper switch moves from 5.5 to 6.5 m/s.** The gallop now drives 1.5-6.5 m/s. Most of v1's unsafe runs at 5.5-7 m/s were Stride self-collisions, where the gallop on its own had almost none.
2. **A torque clamp on the measured actuator curve.** Every step, each leg joint's PD target is moved, if needed, so the torque it asks for fits the bench-measured motor curve. v1 asked for up to 192 N·m at a calf whose motor peaks at 77 N·m.
3. **A new shove net in the slow branch (hh400).** The net that takes over during a shove at low speed is now a version trained 400 more iterations with a stronger heading-hold reward. Falls drop by a quarter on simulator motors and by half on measured motors. This is the only newly trained network; its training is in `policy/training/slow_shove_02_final/`.

| commanded speed | policy that drives |
|---|---|
| below 1.5 m/s | **outer**: the outer router (`outer_policy_training/`) with a second slow net and a brake ramp |
| 1.5 to 6.5 m/s | **gallop**: the gallop chain's push-trained stage (`gallop_chain/stages/14_pushes_2p0_exported_gallop`) |
| above 6.5 m/s | **outer** again (its Stride v3 sprint expert) |

The clamp sits after both and applies at every speed.

## Interface
- **Input:** the stock 360-value deploy observation (`deploy.yaml`), 50 Hz.
- **Output:** 16 actions (12 leg joints, 4 wheels).
- **Commands:** vx -1..8.5 m/s, vy ±0.5 m/s, wz ±1 rad/s, plus the pose commands. `deploy.yaml` is byte-identical to v1's, which is the outer router's contract. The gallop's own training contract differs in three ways: its physics step (it trained at 2.5 ms with decimation 8; the evaluator runs 5 ms with decimation 4, and the policy rate is 20 ms in both), a narrower reverse range (-0.5 m/s) and wider pose ranges.
- **Internal state:** both policies keep heading filters and run on every call, and the clamp wrapper keeps the last 6 raw actions. So `final.pt` must be called exactly once per control step. `reset()` resets all of it.
- **Size and cost:** 2.96 M parameters, 12 MB. About 1.9 ms per call on one laptop CPU core (Intel Core Ultra 5 226V), the same as v1. Not yet timed on a Raspberry Pi 4B.

## How it chooses
- **Band speed `s`.** It follows a rising command at once and a falling one at no more than 3 m/s². So a brake from a sprint does not hand a fast-moving robot straight to the slow nets.
- **Hysteresis.** The gallop takes over when `s` reaches 1.5 m/s and gives control back below 1.2 m/s. The outer policy takes over at **6.5 m/s** and gives control back below **6.0 m/s** (v1: 5.5 and 5.0).
- **Handover.** A linear crossfade of the two action vectors over 0.2 s.
- **Always the outer policy:** reverse commands (vx < 0) and any non-zero pose command, because only the outer policy was trained on those ranges.

## The torque clamp
`Clamp` in `policy/blocks.py`. No learned network, nothing trained.

- **What it limits.** The policy sends PD targets, not torques. The motor torque is `kp (target - q) - kd dq` with kp 40, kd 1 for the leg joints. For each leg joint the clamp moves the target so that this torque, at the joint angle and speed in the newest observation, stays inside the actuator window:
  - **hip and thigh, driving side:** `min(38.71, 53.34 - 0.9759 w - 0.04997 w²)` N·m at `w` rad/s, zero above 24.3 rad/s. This is a fit to the team's bench measurements of the leg actuator.
  - **calf (knee):** the same curve with torque ×2 and speed ÷2, for the 2:1 knee linkage. This is derived, not measured on the knee.
  - **braking side:** flat at the plateau (38.71 / 77.4 N·m). There is no bench data for braking.
  - **wheels:** the simulator's own motor law.
  - Cap 1.0, so no extra margin.

  `policy/clamp_consts.json` holds the gains, scales and observation layout it needs. `policy/clamp_consts.py` regenerates it from this repo's simulator, identically.
- **Isolation.** The simulator, like a real robot, writes the action actually sent, after the clamp, into the `last_action` slots of the next observation. The policies inside never produced the clamped action. So the wrapper keeps their own last 6 raw outputs and writes those into `last_action` before calling them. Without this the clamped policy fell 2.6-3 times as often.
- **What it does not catch.** It holds at the instant the target is sent. Over the following 20 ms the joint keeps moving and the feet strike the ground, so the torque can drift past the curve. On a 12 s flat dash at cmd 8.5 on simulator motors:
  - calf: over the measured curve by more than 5 N·m for 1-7% of the time;
  - thigh and hip: about 0%.

  With the stronger measured motors the knee swings faster and this rises to about 19-25% at the calves. A clamp that predicts the joint over the step halves that, but cost about 1.1-1.6 m/s of top speed, so it is not used here.

## The two policies
**Gallop (1.5-6.5 m/s).** A single MLP (372-512-256-128-16, ELU) that runs a transverse gallop on the legs while driving the wheels. It comes from fourteen warm-started PPO stages (`gallop_chain/README.md`). The last two stages only raise the random push strength: from 1.1 to 1.6 m/s in stage 13, then to 2.0 m/s in stage 14. `final_weights.pt` is stage 14's `model_1200`. The gallop inside `final.pt` is that checkpoint packaged by `iterations/it10_heading/make_submission.py` (rebuild difference 0.0).

**Outer (below 1.5 and above 6.5 m/s).** The outer router (`outer_policy_training/`), rebuilt with the same steps and inputs, plus two additions:
- **Shove net.** The slow branch holds two slow nets: the outer router's spikepush600, and **hh400**, a shove-trained version of it. hh400 is spikepush600's training recipe re-run on the current `dhav1w.xml`, then trained 400 more iterations with the `heading_hold` reward weight raised from -2.5 to -4.0 (`policy/training/slow_shove_02_final/README.md`). It survives hard shoves at low speed much better, but on its own it falls on wet marble. So it drives only while the gyro reports a shove, meaning |wz − wz_cmd| or 0.7 |wx| goes above 1.4-2.2 rad/s; it then holds for 1 s. v2's first build used the new-XML net without the extra 400 iterations (row "without hh400" below).
- **Brake ramp.** A brake that starts above 2.5 m/s lowers the forward command the router sees at no more than 3 m/s². This stops the nose-dive when braking from 4 m/s to 0 with 10 kg on board.

The Stride v3 sprint expert, with its warm-up and retry, is byte-identical to the one in `outer_policy_training/`. `policy/README.md` shows the whole tree and lists every network with its checksum and where it was trained. The outer router's training code and checkpoints are in `outer_policy_training/`, and the gallop's are in `gallop_chain/`.

## Evaluation
**Arena.** 28 suites, each run at seeds 42 and 43, so 4,640 runs per policy:
- 14 stress levels: holdout, hard terrain, L1-L6, and L1v-L6v, which repeat L1-L6 with the motor supply voltage scaled down. They cover rubble, seams, stairs, speed changes, shoves at 2-6 m/s and payloads up to 10 kg.
- 2 flat sprint suites.

Each scenario randomises payload, friction, motor strength and sensor noise, in MuJoCo RK4 at the standard 5 ms step.
- **Unsafe run:** the robot falls (tilt over 70°) or any two of its parts touch.
- **Progress:** distance along the command ÷ distance asked for, capped at 1.

This is a larger arena than v1's model card used (2,576 runs), so v1 was re-run on it.

**Simulator motor model** (the evaluator's straight-line DC law):

| policy | falls | self-collisions | unsafe runs | progress | flat sprint: mean / best 2 s |
|---|---|---|---|---|---|
| **this policy (v2)** | **150** | **390** | **539** | 0.683 | 7.28 / 8.47 m/s |
| v2 without hh400 | 204 | 399 | 602 | 0.678 | 7.28 / 8.47 m/s |
| v1 | 210 | 569 | 779 | 0.684 | 7.46 / 8.73 m/s |
| v1 with the 6.5 m/s switch, no clamp | 196 | 419 | 615 | 0.680 | 7.46 / 8.73 m/s |

**Measured motor curve.** The same arena with the leg motors replaced by the bench-measured curve above. This is evaluation only: the physics step is unchanged.

| policy | falls | self-collisions | unsafe runs | progress | flat sprint: mean / best 2 s |
|---|---|---|---|---|---|
| **this policy (v2)** | **74** | 482 | **554** | 0.702 | **6.69 / 8.40 m/s** |
| v2 without hh400 | 143 | 477 | 620 | 0.699 | 6.67 / 8.19 m/s |
| v1 | 177 | 635 | 812 | 0.709 | 6.55 / 8.18 m/s |
| v1 with the 6.5 m/s switch, no clamp | 165 | 491 | 656 | 0.701 | 6.55 / 8.18 m/s |

Against v1:
- **Unsafe runs:** 31-32% fewer on both motor models. Self-collisions fall most, from the switch move.
- **Falls:** 29% fewer on simulator motors, 58% fewer on measured motors. hh400 brings most of the fall reduction (heavy shoves at low speed: 350-400 N cross shoves with 10 kg, a shove while crossing a seam, a sideways command with shoves); the clamp brings the rest on measured motors.
- **Progress:** about the same (0.683 vs 0.684 on simulator motors, 0.702 vs 0.709 on measured motors).
- **Sprint:** 0.2-0.3 m/s slower on simulator motors, slightly faster on measured motors.

Against v2 without hh400, the only scenarios that got worse are shoves at 5.5 m/s during the gallop hand-over (+2 to +7 falls of 32). Flat runs are identical: hh400 never drives without a shove.

**Flat speed sweep** (one 12 s run per command, no falls; "holds" = mean speed over 6-12 s):

| command (m/s) | 1 | 2 | 3 | 4 | 5 | 5.5 | 6 | 6.5 | 7 | 7.5 | 8 | 8.5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| holds, simulator motors | 0.87 | 2.74 | 3.58 | 4.33 | 5.14 | 5.41 | 5.68 | 6.69 | 6.76 | 6.27 | 6.23 | 8.19 |
| best 2 s, simulator motors | 0.91 | 2.75 | 3.59 | 4.35 | 5.18 | 5.45 | 5.72 | 6.71 | 6.78 | 6.94 | 7.03 | 8.21 |
| holds, measured motors | 0.87 | 2.74 | 3.58 | 4.50 | 5.28 | 5.59 | 5.72 | 7.09 | 7.12 | 7.59 | 6.51 | 5.57 |
| best 2 s, measured motors | 0.91 | 2.75 | 3.59 | 4.52 | 5.32 | 5.63 | 5.77 | 7.11 | 7.14 | 7.63 | 7.59 | 8.14 |

At 7.5-8.5 m/s Stride's sprint retry sometimes drops speed and builds it up again, so the held speed there varies from run to run.

**Torque on a 12 s flat dash at cmd 8.5** (simulator motors), share of time the requested torque is more than 5 N·m over the measured curve:

| joint | v1 | v2 |
|---|---|---|
| front calf | 50% | 1% |
| rear calf | 37% | 7% |
| front thigh | 45% | 0% |
| largest calf request | 192 N·m | 83 N·m |
| largest thigh request | 75 N·m | 43 N·m |

**Repo speed battery** (`scripts/eval_hs_dhav1w.sh submission/final.pt`, flat): 41 of 41 runs, no falls.

## Known limitations
- **Slower at the top end on simulator motors.** The best 2 s drops from 8.73 to 8.47 m/s and the sprint mean by 0.2-0.3 m/s.
- **Calf overshoot within the step,** described under the clamp. On the measured motors the calves still go more than 5 N·m over the curve for about a fifth of a top-speed dash.
- **The measured curve is partly assumed.** The knee curve is derived from the hip/thigh actuator, and the braking side and the battery voltage were not measured; the bench ran on a 27.5 V supply.
- **The gallop tops out near 6 m/s,** so commands between about 6 and 6.5 m/s run a little under the command until the switch hands over to Stride.
- **Stairs.** The gallop stops dead at the first 10 cm step (progress 0.04-0.24). It doesn't fall often: 3 unsafe runs out of 80 stair runs on simulator motors and 5 on measured motors, against 2 and 4 for v1. But it doesn't climb either.
- **No sideways motion.** The gallop and both slow nets ignore the sideways command (vy): asked for 0.5 m/s sideways while standing, the robot stays put. Routing sideways commands to Stride at low speed made it move sideways but added 30-45 falls with 10 kg on board or under side shoves, so it is not done.
- **Fewer networks was tried and is not used.** Letting Stride's robust net take over from 6 m/s (so its nominal net drives only reverse and pose commands), and using one classifier instead of each ensemble of three, ran the 0.1-0.3 m/s faster sprint but added 3-25 unsafe runs (more self-collisions in brakes from 6-7 m/s), so the switching is unchanged.
- **hh400 is not a standalone policy.** On its own it falls on wet marble; it only drives during shoves.
- **Hard brakes from a sprint** switch networks twice while still moving: Stride, then the gallop, then the slow nets.
- **Stage 14 trained with a payload bug.** In the code it ran, every simulated robot shared one payload draw instead of each getting its own (details in `gallop_chain/stages/14_pushes_2p0_exported_gallop/STAGE.md`). All evaluation numbers above come from that trained policy.
- **Sim only.** Nothing here has run on the real robot.

## Checksums (sha256)
- `final.pt`: `11b37a799a5ca75397038eb6f5d21e2289b1e1b2ce532fa9f18a46bb8273a662`. TorchScript debug members removed. `python -I policy/build.py <out> --check submission/final.pt` rebuilds it from `policy/nets/` with max action difference 0 over 3,072 stateful steps (commands 0-9 m/s with reverse, sideways, turn, pose and gyro-shove segments); the archive bytes, and so the checksum, change with build time.
- `final_weights.pt`: `88b8a65a3ed8440774599a70d00b1379b5489c299a862b47e31859349c1284ab` (gallop stage 14, `model_1200`), unchanged from v1.
