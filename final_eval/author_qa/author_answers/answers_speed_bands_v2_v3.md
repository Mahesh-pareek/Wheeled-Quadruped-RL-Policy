# Answers: speed bands v3 and v2 questions

Measurements marked "re-measured" were run on 29 Nov on the shipped files (v3 `submission/final.pt` sha 21b083ae…, v2 at ce57ef0) in the team backtester, MuJoCo RK4 at the standard 5 ms step, seed 42. Each is one run unless stated.

## Both PRs

**Q1.** I don't have a record of the thread count or statistic behind the card's 1.9 ms; treat it as a mean. Re-measured: torch 2.13.0, `torch.set_num_threads(1)`, batch 1, `inference_mode`, 3,000 calls after 200 warm-up calls, command 8.5:
- v2: mean 2.84 ms, p99 3.22, max 6.2
- v3: mean 2.48 ms, p99 2.80, max 3.0

The laptop had five other simulations running, so these are on the high side. Neither build has been timed on a Raspberry Pi 4B. Every network runs on every call (2.96 M parameters), so the Pi time has to be measured before deciding how many networks the tree can hold.

**Q2.** No. Both builds were exported only as TorchScript (`torch.jit.script`), with no ONNX or trace export and no action-for-action comparison. Two things would break in a naive conversion:
- The state (heading filters, switching latches and timers, Stride's sprint weight, and in v2 the clamp's last 6 actions) lives in buffers updated in place on every call.
- The switching uses `torch.where` blends.

A trace or ONNX export would need that state made into explicit inputs and outputs.

**Q3.** No backtester commit hash was recorded for the arena runs. The robot XML declares RK4, 0.5 ms, `impratio="100"` and elliptic cones. Every arena scenario overrides only `sim_timestep` to 0.005, so the arena ran RK4 at 5 ms with impratio 100. Neither build has been run at 0.5 ms.

**Q4.** Each stage's seed is recorded in its `params/agent.yaml`. It is 42 for every stage except gallop stage 05 and sideways slow-net stage 03, which use 1201. A training rebuild reproduces a checkpoint only statistically, because GPU simulation and training are not deterministic. The exact parts are the exports: each net in `policy/nets/` is re-exported from its stored checkpoint, and `python -I policy/build.py <out> --check submission/final.pt` rebuilds `final.pt` with action difference 0 over 3,072 stateful steps.

**Q5.** No direct comparison. All evaluation ran at 5 ms with decimation 4, the deploy contract. Stages 10-14 moved to 2.5 ms because at 5 ms in training the gaits could not sprint (about 4 m/s); 2.5 ms brought back about 8 m/s. The policy runs at 50 Hz either way (5 ms × 4 = 2.5 ms × 8 = 20 ms). The physics step is the simulator's integration step, not a motor loop; on the robot the PD loop runs in the drives. What the real robot will do is unknown. The organisers' 0.5 ms is closer to the 2.5 ms the gallop trained at than to the 5 ms we evaluated at, but that is untested.

## v3

**Q6.** The arena is being re-run on the shipped file. Interim result on simulator motors, 510 of 585 scenarios (4,045 runs per policy):

| file | falls | unsafe | progress |
|---|---|---|---|
| v3 shipped | 346 | 741 | 0.706 |
| v2 | 138 | 501 | 0.715 |
| v3 as measured on the card (Stride nominal in its slot) | 334 | 849 | 0.709 |

The measured-motor half follows. On safety, v2 is the stronger final. v3's gains are sideways moves from a standstill and rolling at 1-2 m/s.

**Q7.** The card doesn't record the window for its figure. Re-measured on the shipped file: flat ground, cmd 8.5 from standing for 20 s, using the simulator's ground-truth body velocity (the policy itself has no velocity sensor).

| | simulator motors | measured motors |
|---|---|---|
| mean body vy | +0.05 m/s | +0.07 m/s |
| vy RMS | 0.25 m/s | 0.16 m/s |
| lateral excursion over the dash | 3.3 m | 9.8 m |

Today it shows mainly as a slow heading drift that adds up to metres, not a steady sideways slip. The cause is in the sprint net's training: it scaled the sideways-tracking reward down to 0.1× above 7 m/s (`GATE_VY_SCALE=1.0:7.0:0.1`). Fine-tunes without that scaling are prepared but not trained yet.

**Q8.** Re-measured on the shipped v3 with the clamp off, cmd 8.5 from standing for 20 s. The 160-180 N·m spikes happen in the first 1.5 s, Stride's warm-up, when the robust net drives and the sprint net has not been blended in yet. They come from neither the gallop nor the sprint net.

| calf requested torque | simulator motors | measured motors |
|---|---|---|
| 0-1.5 s (robust net): max / p95 | 176 / 131 N·m | 164 / 113 N·m |
| from 2 s (sprint net): max / p95 | 97 / 64 N·m | 89 / 57 N·m |

The applied torque stays at the curve (80 / 77 N·m). The gallop band was not checked in this run. All v3 arena numbers are with the clamp off; v3 with `clamp_on: true` has not been through the arena.

**Q9.** slow_calm was evaluated only with the hip clamp, which is applied at export, so every evaluation used the clamped file. It has the same observation and action interface as spikepush600 (the 360-value deploy observation, 16 actions, the same `deploy.yaml`), but the export settings differ:
- slow_calm: `make_submission.py model_600.pt params sideways_slow --sym 0 --vx 7.0` (no `--add_gI`), then `policy/hip_clamp.py … 25`.
- v2's spikepush600: `make_submission.py model_600.pt params spikepush600 --add_gI 12 --vx 7.0` (`outer_policy_training/slow_net/05_pushes_1p6_exported_slow_calm/README.md`). With no `--sym`, it gets the default 0.5 mirror weight. So spikepush600 has sym 0.5 and gI 12; slow_calm has sym 0 and gI 0.

**Q10.** Not tested on its own. In v3 it always runs inside the SlowNet block, with hh400 taking shoves. Its training ended with 1.1→1.6 m/s pushes, like spikepush600's, but given your finding, I'd keep the SlowNet block and hh400 with it.

**Q11.** From `policy/blocks.py` (`SlowNet`):
- **Signal:** `dist = max(|wz − wz_cmd|, 0.7·|wx|)`, in rad/s. That is the gyro yaw-rate error against the command, or 0.7 × the roll rate, whichever is larger.
- **on_lo / on_hi:** the shove net's weight is a smoothstep of `dist` over 1.4 to 2.2 rad/s.
- **Latch:** at weight 0.5 or more, it latches on and stays until `dist` has been at or below 1.4 for `hold_s` = 1.0 s.
- **Ramps:** the latch rises over `in_s` = 0.1 s and falls over `out_s` = 0.4 s.

**Q12.** The wheel inertia. Only the two legs-only stages changed: the current `dhav1w.xml` has 0.0007 / 0.0012 kg m², where the F2 router's run used 0.0012 / 0.0022. Every stage from it10_sfw on already used the current model in both runs. Details are in `outer_policy_training/slow_net/LEGS_ONLY_STAGES.md`.

**Q13.** `--gain` calls `add_integral_gain` (`outer_policy_training/stride_v3/iterations/stride_control/policy.py`). For each of the 6 history frames, it adds 0.125 × gain × the first-layer weights of the yaw-rate input to the heading-integral feature input. The actor then reads integrated heading error as extra yaw rate, which gives heading hold without training. 12 is the gain every heading export has used since it11_b600 (`make_submission.py --add_gI 12`), and Stride used it for its own warm starts. `--tau-i 4` is the integrator's 4 s time constant; `--symmetry 0` turns mirror averaging off.

**Q14.** Stage 13 is clean. It predates the bug, both the original and the sideways version: `motor_supply` is not in stage 13's `code.patch` or in either sideways patch. The v3 gallop trained with a payload per robot.

**Q15.** Re-measured: cmd −1.0 for 15 s on flat ground gives −1.04 m/s, no fall, max tilt 4.8-4.9°, vy 0, yaw rate 0.02 rad/s, on both motor models. At −0.5 it gives −0.55 m/s. Not tested on rough ground or with a payload.

**Q16.** It isn't ours: another team member added it on the v2 branch in the commit "Add optional Stride stability policy with matched validation results". Its README says the 72/84 vs 52/84 comparison comes from the team's realism backtester; the case list is in `policy/alternatives/stride_stability_v1/03_results/matched_84_cases.json`. Its author should say whether it is a candidate. It hasn't been through our arena.

## v2

**Q17.** No knee or braking measurement is available. The bench data covers the hip/thigh actuator on the driving side only.

**Q18.** Don't know the robot's actual supply voltage. For a 7S Li-ion pack: about 25.2-25.9 V nominal, 29.4 V full, about 21 V near empty. The bench's 27.5 V is roughly mid-charge.

**Q19.** No. The v3 gallop is a stage 13 checkpoint, which is free of the bug. Stage 14 was not re-trained.

**Q20.** The per-suite breakdown wasn't kept; the extra unsafe runs were self-collisions in brakes from 6-7 m/s. Whether to accept it as a fallback depends on the Pi timing in Q1.

**Q21.** In v2, Stride's sprint gate and recovery are on. At 7.5-8.5 m/s the gate sometimes rejects the sprint, recovery holds the speed down, and the sprint is retried. The 6-12 s hold window of that one run caught such a retry. The same run's best 2 s was 8.14 m/s, so the top speed is still reached; the hold varies from run to run. In v3 the gate and recovery are off.

**Q22.** Don't know what the hidden simulator contains. The gallop chain has no step training, and no fix is in progress.
