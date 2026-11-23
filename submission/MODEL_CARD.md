# Model card: speed bands v2 (`final.pt`)

Speed bands v1 with two changes and no new training:

1. **The upper switch moves from 5.5 to 6.5 m/s.** The gallop now drives 1.5-6.5 m/s. Most of v1's unsafe runs at 5.5-7 m/s were Stride self-collisions, where the gallop on its own had almost none.
2. **A torque clamp on the measured actuator curve.** Every step, each leg joint's PD target is moved, if needed, so the torque it asks for fits the bench-measured motor curve. v1 asked for up to 192 N·m at a calf whose motor peaks at 77 N·m.

| commanded speed | policy that drives |
|---|---|
| below 1.5 m/s | **outer**: the outer router (`outer_router/`) with a second slow net and a brake ramp |
| 1.5 to 6.5 m/s | **gallop**: the gallop chain's push-trained stage (`gallop_chain/stages/14_push16to20`) |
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
Built by `speed_bands/build/clamp/clamp.py`. No learned network, nothing trained.

- **What it limits.** The policy sends PD targets, not torques. The motor torque is `kp (target - q) - kd dq` with kp 40, kd 1 for the leg joints. For each leg joint the clamp moves the target so that this torque, at the joint angle and speed in the newest observation, stays inside the actuator window:
  - **hip and thigh, driving side:** `min(38.71, 53.34 - 0.9759 w - 0.04997 w²)` N·m at `w` rad/s, zero above 24.3 rad/s. This is a fit to the team's bench measurements of the leg actuator.
  - **calf (knee):** the same curve with torque ×2 and speed ÷2, for the 2:1 knee linkage. This is derived, not measured on the knee.
  - **braking side:** flat at the plateau (38.71 / 77.4 N·m). There is no bench data for braking.
  - **wheels:** the simulator's own motor law.
  - Cap 1.0, so no extra margin.

  `clamp/consts.json` holds the gains, scales and observation layout it needs. `clamp/consts.py` regenerates it from this repo's simulator, identically.
- **Isolation.** The simulator, like a real robot, writes the action actually sent, after the clamp, into the `last_action` slots of the next observation. The policies inside never produced the clamped action. So the wrapper keeps their own last 6 raw outputs and writes those into `last_action` before calling them. Without this the clamped policy fell 2.6-3 times as often.
- **What it does not catch.** It holds at the instant the target is sent. Over the following 20 ms the joint keeps moving and the feet strike the ground, so the torque can drift past the curve. On a 12 s flat dash at cmd 8.5 on simulator motors:
  - calf: over the measured curve by more than 5 N·m for 1-7% of the time;
  - thigh and hip: about 0%.

  With the stronger measured motors the knee swings faster and this rises to about 19-25% at the calves. A clamp that predicts the joint over the step halves that, but cost about 1.1-1.6 m/s of top speed, so it is not used here.

## The two policies
**Gallop (1.5-6.5 m/s).** A single MLP (372-512-256-128-16, ELU) that runs a transverse gallop on the legs while driving the wheels. It comes from fourteen warm-started PPO stages (`gallop_chain/README.md`). The last two stages only raise the random push strength: from 1.1 to 1.6 m/s in stage 13, then to 2.0 m/s in stage 14. `final_weights.pt` is stage 14's `model_1200`. The gallop inside `final.pt` is that checkpoint packaged by `iterations/it10_heading/make_submission.py` (rebuild difference 0.0).

**Outer (below 1.5 and above 6.5 m/s).** The outer router (`outer_router/`), rebuilt with the same steps and inputs, plus two additions:
- **Shove net.** The slow branch holds two copies of the outer router's slow net, spikepush600: the original, and the same training recipe re-run on the current `dhav1w.xml`. The new copy survives shoves better but holds heading worse in calm running. So it drives only while the gyro reports a shove, meaning |wz − wz_cmd| or 0.7 |wx| goes above 1.4-2.2 rad/s; it then holds for 1 s.
- **Brake ramp.** A brake that starts above 2.5 m/s lowers the forward command the router sees at no more than 3 m/s². This stops the nose-dive when braking from 4 m/s to 0 with 10 kg on board.

The Stride v3 sprint expert, with its warm-up and retry, is byte-identical to the one in `outer_router/`. `speed_bands/README.md` lists every input with its checksum and where its training code is. The outer router's training code and checkpoints are in `outer_router/`, and the gallop's are in `gallop_chain/`.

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
| **this policy (v2)** | **204** | **399** | **602** | 0.678 | 7.28 / 8.47 m/s |
| v1 | 210 | 569 | 779 | 0.684 | 7.46 / 8.73 m/s |
| v1 with the 6.5 m/s switch, no clamp | 196 | 419 | 615 | 0.680 | 7.46 / 8.73 m/s |

**Measured motor curve.** The same arena with the leg motors replaced by the bench-measured curve above. This is evaluation only: the physics step is unchanged.

| policy | falls | self-collisions | unsafe runs | progress | flat sprint: mean / best 2 s |
|---|---|---|---|---|---|
| **this policy (v2)** | **143** | **477** | **620** | 0.699 | **6.67 / 8.19 m/s** |
| v1 | 177 | 635 | 812 | 0.709 | 6.55 / 8.18 m/s |
| v1 with the 6.5 m/s switch, no clamp | 165 | 491 | 656 | 0.701 | 6.55 / 8.18 m/s |

Against v1:
- **Unsafe runs:** 23-24% fewer on both motor models. Most of the gain is self-collisions, from the switch move.
- **Falls:** 3% fewer on simulator motors, 19% fewer on measured motors. The clamp brings most of the measured-motor fall reduction.
- **Progress:** 0.9-1.4% lower.
- **Sprint:** 0.2-0.3 m/s slower on simulator motors, the same or faster on measured motors.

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
- **Hard brakes from a sprint** switch networks twice while still moving: Stride, then the gallop, then the slow nets.
- **Stage 14 trained with a payload bug.** In the code it ran, every simulated robot shared one payload draw instead of each getting its own (details in `gallop_chain/stages/14_push16to20/STAGE.md`). All evaluation numbers above come from that trained policy.
- **Sim only.** Nothing here has run on the real robot.

## Checksums (sha256)
- `final.pt`: `5648f37982dbcaf3fc865deb5217d965e724f126a7d141f0b0fb6d0c7ee0a766`. TorchScript debug members removed. `speed_bands/build/build.sh` rebuilds it with max action difference 0.0 over 3,072 stateful steps that sweep the command from 0 to 9 m/s (the archive bytes, and so the checksum, change with build time).
- `final_weights.pt`: `88b8a65a3ed8440774599a70d00b1379b5489c299a862b47e31859349c1284ab` (gallop stage 14, `model_1200`), unchanged from v1.
