# Model card: speed bands v1 (`final.pt`)

One TorchScript policy for the DHAV-1W that holds two complete policies and picks one by the commanded forward speed:

| commanded speed | policy that drives | why |
|---|---|---|
| below 1.5 m/s | **outer**: the PR #17 router with a second slow net and a brake ramp | fewest falls at low speed |
| 1.5 to 5.5 m/s | **gallop**: the gallop chain's push-trained stage (`gallop_chain/stages/14_push16to20`) | about a quarter of PR #17's unsafe runs in this range |
| above 5.5 m/s | **outer** again (its Stride v3 sprint expert) | the only network that reaches 8.7 m/s |

## Interface
- **Input:** the stock 360-value deploy observation (`deploy.yaml`), 50 Hz.
- **Output:** 16 actions (12 leg joints, 4 wheels).
- **Commands:** vx -1..8.5 m/s, vy ±0.5 m/s, wz ±1 rad/s, plus the pose commands. `deploy.yaml` is PR #17's contract, unchanged. The gallop's own training contract differs in three ways: its physics step (it trained at 2.5 ms with decimation 8; the evaluator runs 5 ms with decimation 4, and the policy rate is 20 ms in both), a narrower reverse range (-0.5 m/s) and wider pose ranges.
- **Internal state:** both policies keep heading filters and run on every call, so `final.pt` must be called exactly once per control step. `reset()` resets both.
- **Size and cost:** about 2.96 M parameters, 12 MB. 1.9-2.5 ms per call on one laptop CPU core (Intel Core Ultra 5 226V). Not yet timed on a Raspberry Pi 4B.

## How it chooses
- **Band speed `s`.** It follows a rising command at once and a falling one at no more than 3 m/s². So a brake from a sprint does not hand a fast-moving robot straight to the slow nets.
- **Hysteresis.** The gallop takes over when `s` reaches 1.5 m/s and gives control back below 1.2 m/s. The outer policy takes over at 5.5 m/s and gives control back below 5.0 m/s.
- **Handover.** A linear crossfade of the two action vectors over 0.2 s.
- **Always the outer policy:** reverse commands (vx < 0) and any non-zero pose command, because only the outer policy was trained on those ranges.

## The two policies
**Gallop (1.5-5.5 m/s).** A single MLP (372-512-256-128-16, ELU) that runs a transverse gallop on the legs while driving the wheels. It comes from fourteen warm-started PPO stages (`gallop_chain/README.md`). The last two stages only raise the random push strength: from 1.1 to 1.6 m/s in stage 13, then to 2.0 m/s in stage 14. `final_weights.pt` is stage 14's `model_1200`. The gallop inside `final.pt` is that checkpoint packaged by `iterations/it10_heading/make_submission.py` (rebuild difference 0.0).

**Outer (below 1.5 and above 5.5 m/s).** PR #17's router, rebuilt with the same steps and inputs, plus two additions:
- **Shove net.** The slow branch holds two copies of PR #17's slow net, spikepush600: the original, and the same training recipe re-run on the current `dhav1w.xml`. The new copy survives shoves better but holds heading worse in calm running. So it drives only while the gyro reports a shove, meaning |wz − wz_cmd| or 0.7 |wx| goes above 1.4-2.2 rad/s; it then holds for 1 s.
- **Brake ramp.** A brake that starts above 2.5 m/s lowers the forward command the router sees at no more than 3 m/s². This stops the nose-dive when braking from 4 m/s to 0 with 10 kg on board.

The Stride v3 sprint expert, with its warm-up and retry, is byte-identical to PR #17. `speed_bands/README.md` lists every input with its checksum and where its training code is. PR #17's training code and checkpoints are in `outer_router/`, and the gallop's are in `gallop_chain/`.

## Evaluation
**Arena.** Levels L0a-L6 cover holdout, rubble, stress, seams, speed changes, mid-speed shoves and payloads. Each scenario runs 8 times with randomised payload, friction, motor strength and sensor noise, at seeds 42 and 43, in MuJoCo RK4 at the standard 5 ms step. That is 2,576 runs per policy.
- **Unsafe run:** the robot falls (tilt over 70°) or any two of its parts touch.
- **Progress:** distance along the command ÷ distance asked for, capped at 1.

| policy | falls | self-collisions | unsafe runs | progress | sag levels (L1v-L6v), unsafe | best 2 s, flat dash cmd 8.5 |
|---|---|---|---|---|---|---|
| **this policy** | **107** | **280** | **387** | **0.744** | **392** | **8.73 m/s** |
| PR #17 | 192 | 679 | 871 | 0.716 | 831 | 8.73 m/s |
| outer policy alone | 164 | 664 | 828 | 0.715 | not run | 8.73 m/s |
| gallop alone | 125 | 169 | 294 | 0.737 | 295 | 5.93 m/s |

The sag levels repeat L1-L6 with the motor supply voltage scaled down (2,064 runs per policy).

**By commanded speed**, against PR #17 (falls / unsafe runs, then progress):

| band (m/s) | this policy | PR #17 |
|---|---|---|
| 0-1.5 | 44 / 65, 0.70 | 40 / 92, 0.70 |
| 1.5-3.5 | 10 / 64, 0.88 | 98 / 312, 0.81 |
| 3.5-5.5 | 30 / 100, 0.79 | 31 / 280, 0.79 |
| 5.5-7 | 23 / 127, 0.67 | 15 / 150, 0.65 |
| 7.5-8 | 0 / 31, 0.56 | 8 / 37, 0.53 |

**Repo speed battery** (`scripts/eval_hs_dhav1w.sh submission/final.pt`, flat): 41 of 41 runs, no falls.

## Known limitations
- **5.5-7 m/s is the weak band.** Stride drives there and self-collides far more than the gallop: 127 unsafe runs, against 38 for the gallop on its own. Moving the upper switch to about 7 m/s would trade speed in that range for safety. Not tested yet.
- **Stairs.** The gallop stops dead at the first 10 cm step (progress 0.04-0.08). It doesn't fall: 1 unsafe run out of 48 on stairs, where PR #17 has 4. But it doesn't climb either. The policy can't tell from its own sensors that it's stuck: at 2-3 m/s on flat ground the gallop rolls with even stiller legs than when stuck, and the wheels spin in both cases.
- **Hard brakes from a sprint** switch networks twice while still moving: Stride, then the gallop, then the slow nets. The arena shows no falls above 7.5 m/s, but this path has not been tested on its own.
- **Stage 14 trained with a payload bug.** In the code it ran, every simulated robot shared one payload draw instead of each getting its own (details in `gallop_chain/stages/14_push16to20/STAGE.md`). All evaluation numbers above come from that trained policy.
- **Sim only.** Nothing here has run on the real robot.

## Checksums (sha256)
- `final.pt`: `47fffaa62debd5ccea9e501b03b1c78ffd2479f0f67874ec088b34fdc0f43423`. TorchScript debug members removed. `speed_bands/build/build.sh` rebuilds it with max action difference 0.0 over 4,000 steps that cross every band edge (the archive bytes, and so the checksum, change with build time).
- `final_weights.pt`: `88b8a65a3ed8440774599a70d00b1379b5489c299a862b47e31859349c1284ab` (gallop stage 14, `model_1200`).
