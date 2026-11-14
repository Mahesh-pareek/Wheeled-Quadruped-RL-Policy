# stride-realism v1: PR #17 v3 without the 3 m/s recovery hold, with a realism-trained sprint actor

Terms are defined in [`GLOSSARY.md`](GLOSSARY.md). Build, training chain, exact settings and every evaluation number:
[`stride_realism/README.md`](../stride_realism/README.md). PR #17's own card (architecture, router, arena results) is kept
unchanged at [`stride_realism/PR17_MODEL_CARD.md`](../stride_realism/PR17_MODEL_CARD.md); everything it says about the
slow net, the router, the input clip and the deploy contract still holds.

One TorchScript `final.pt` for the DHAV-1W. Input: the standard 360-value deploy observation. Output: 16 actions at 50 Hz.
Deploy contract: PR #17's (Stride v3's), vx -1..8.5, vy ±0.5, wz ±1. `deploy.yaml` and `agent.yaml` are PR #17's with
the two gate values set to what `final.pt` uses (threshold 0.7, recovery threshold 0) and one header line.

## What changed from PR #17 (all inside Stride's traction policy, used only for requests above 7 m/s)
```
PR #17 final.pt ──> TractionPolicy ──> recovery hold (10 ticks of low sprint confidence -> 3 m/s for 3 s)   ──> off
                                   ├─> sprint-confidence gate 0.9                                            ──> 0.7
                                   └─> sprint actor: PR #14 selected_sprint model_400                        ──> it29_n model_2300
```
- **Recovery hold off.** Under realistic sensing (Mahony attitude, sensor noise, 5 ms delay) PR #17's sprint confidence
  stays low, so the hold kept the robot at 3 m/s for most of a full-stick run. This change alone gives the whole
  realistic-sensing gain (realistic suite 4.72 -> 5.89 on seed 42; PR #17 with only this change scores the same).
- **Gate 0.9 -> 0.7.** Under realistic sensing the sprint still almost never engages; with ideal sensing it engages more.
- **Sprint actor** (`submission/final_weights.pt`): PR #14's selected_sprint actor fine-tuned for 1900 iterations in five
  links, with the behaviour anchor to model_400 kept throughout: IMU-filtered tilt input, gyro bias, 0-10 ms command
  delay, then mixed surfaces (ice, sand, rough ground), a 0-5 kg payload in 35% of episodes, and finally a 0-10 ms
  sub-step sensor delay. It drives only where the gate admits the sprint.
- **Not done: opening the gate fully.** That makes the new actor sprint under realistic sensing too (realistic 6.15-6.26,
  harsh preset 21 / 21 safe) but more than doubles unsafe runs on PR #17's > 7 m/s arena cases (7 -> 18 of 144, rubble).

## Results (PR #22 backtester, organisers' physics: 0.5 ms RK4, impratio 100)
| preset | PR #17 (`b61dcc2`) | **this** |
|---|---|---|
| realistic sensing, 21 cases at an 8.5 m/s stick, seeds 42 / 1 / 2 | 4.72 / 4.66 / 4.67, 63 / 63 safe | **5.89 / 5.78 / 5.73**, 63 / 63 safe |
| robustness mode (payload, friction, actuator strength), 42 runs | 4.63, 42 / 42 safe | **5.49**, 42 / 42 safe |
| harsh margin: 10 ms delay + 5 ms observation delay + Mahony kp 1.0 | 4.13, 20 / 21 safe | **4.99**, 19 / 21 safe |
| organiser-ideal sensing, the same 21 cases | 5.65, 21 / 21 safe | **5.96**, 21 / 21 safe |
| organiser-ideal, flat 100 m at 8.5 m/s, 0 / 5 kg | **13.52 s / 15.29 s** | 14.83 s / 15.72 s |
| PR #17's arena cases above 7 m/s, 18 x 8 randomized trials | 7 unsafe / 144 (4 falls), 4.10 m/s | **5 unsafe / 144 (4 falls), 4.48 m/s** |

Score = mean forward speed over the cases, unsafe (fall or self-collision) counted as 0. The organisers' 92-case battery
and the > 7 m/s arena cases are in the README.

## Known limitations
- **The new sprint actor barely runs under realistic sensing** (the gate). The realistic gain is from the recovery hold;
  more realistic speed needs sprint-confidence classifiers retrained on realistic sensing.
- **Slower flat sprint under ideal sensing**: flat 100 m 14.83 s vs PR #17's 13.52 s; grass 16.15 vs 13.68 s on the
  envelope case. The mixed-surface training traded about 0.6 m/s of flat top speed for rough-ground, payload and slope speed.
- **Harsh-sensing margin**: 2 of 21 cases self-collide (PR #17: 1).
- **Terrain still limits speed**: 5 kg on marble 4.8 m/s, +5° slope 5.5 m/s under realistic sensing.
- **Organisers' battery** (92 cases, up to 3 m/s): 92 / 92 safe, but fewer missions completed than PR #17's previous head
  (terrain 21 vs 27 of 51); comparison with PR #17's current head pending.
- **Not re-run**: PR #17's arena levels below 7 m/s, the scorecard, videos.
- The realistic presets are this team's reading of PR #22's realism options, not organiser data.
