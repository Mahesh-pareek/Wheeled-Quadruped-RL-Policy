# F2 router v2: Stride v3 + spike600, hard switch at 2.0 / 2.5 m/s, Stride step-warmup

Terms (unsafe run, flat dash, best 2 s, speed memory, Stride, spike600, levels L0a-L4mid, ...) are defined in [`GLOSSARY.md`](GLOSSARY.md).

One TorchScript `final.pt` for the DHAV-1W. Input: the standard 360-value deploy observation. Output: 16 actions
(12 leg position targets + 4 wheel velocity targets) at 50 Hz. The deploy contract (`deploy.yaml`) is Stride v3's,
unchanged: vx -1..8.5, vy ±0.5, wz ±1, same observation order, gains and default pose.

## Architecture

```
360-d observation ──┬──> slow net: spike600 (it21b fine-tune, 1 MLP)            ──┐
                    │                                                              ├─> (1-w)*slow + w*fast -> 16 actions
                    └──> fast net: Stride v3 (5 actors + 6 classifiers, PR #14) ──┘
                              wrapped by step-warmup

speed memory s = max(cmd_x, min(s_prev, max(v_wheels, s_prev - 3 m/s^2 * 0.02 s)))
selection: fast when s >= 2.5, slow when s <= 2.0, otherwise keep the previous selection (hysteresis)
w moves to the selected net at 1/0.2 s (timed 0.2 s crossfade; never rests half-and-half)
amendments: Stride keeps control when cmd_x < -0.5 or any pose command is non-zero (s forced to 2.7)
```

Both nets run every tick. 13 networks in total (spike600 + Stride's nominal, pose, robust, sprint and recovery actors
+ 3 sprint-confidence and 3 grip classifiers), ~2.24 M parameters.

**Slow net, spike600** (`router_f2/inputs/spike600`): it21b (PR #12's it21_b model 1600) fine-tuned for 600
iterations with one change: the 1.5 cm self-clearance penalty also covers the 8 trunk-front-spike x front-thigh pairs
(`XTC_SPIKE=1`, `iterations/self_clearance.py`). Stage `spike_a` in `scripts/chain/chain_stage.sh`.

**Fast net, Stride v3** (`router_f2/inputs/stride_v3`): byte-identical to PR #14's `submission/final.pt`, wrapped by
`router_f2/build/stride_retry.py --retry_s 0`. Stride's low-confidence recovery route (above a 7 m/s request,
10 ticks of filtered sprint score < 0.35 -> 3 s at 3 m/s) used to fire after any command step above 7 (the score is an
EMA that starts near 0 after a stand), and the slow gait kept it locked at 3.7-4.7 m/s. The wrapper suppresses that
route for 75 ticks after the command crosses 7, which is what Stride already does at episode start. Stride's
tilt/rate/innovation guard is untouched.

## Why the switch sits at 2.0 / 2.5 m/s
The arena shows where each net is stronger. Around 2 m/s under a 300 N lateral shove with 10 kg (L3), Stride falls 8/16
and spike600 0/16; from 3 to 6 m/s under the same shoves (L4mid) it is the other way round (cruise 3.0: Stride 0/16,
spike600 9/16; cruise 5.0: 1 vs 14; step 3 -> 7 with a shove: 0 vs 15). Hand-overs at 4.0/4.5 or 5.0/5.5 won on L0a-L3
but failed L4mid; 2.0/2.5 keeps cmd 2 on spike600 and everything from 2.5 m/s up on Stride.

## Results (arena, MuJoCo RK4 5 ms, L0a + L0b + L1 + L2 + L3 = 624 runs per seed)

| policy | falls s42 / s43 | unsafe runs (fall or self-collision) s42 / s43 | flat dash cmd 8.5, best 2 s |
|---|---|---|---|
| **this (v2, switch 2.0 / 2.5)** | **36 / 39** | **79 / 71** | **8.73 m/s** |
| v1 (switch 0.45 / 0.65) | 47 / 47 | 95 / 87 | 8.73 |
| router A (smooth blend 0.3-0.8, it21b slow net) | 48 / 53 | 114 / 105 | 8.73 |

Versus v1, per case: clean->fall 7 / 8, fall->clean 18 / 16; clean->unsafe 5 / 6, unsafe->clean 21 / 22. Progress on
cmd >= 2 runs +0.3 %. L4mid (4-6 m/s seams, 120 runs per seed): identical to v1 on every case (falls 8 / 5).
Gains: low-grip wet floor, shoves around 2 m/s (L3), braking hand-overs. Costs: a shove right after a 0 -> 2 step
(+4 falls per seed) and slick stairs at 2 m/s with a heavy payload (+2 / +3).
Step-warmup fixes flat stand->8.5 (best 2 s 4.58 -> 8.65 m/s). Levels: `arena/levels` (L0a holdout, L0b hard terrain,
L1 rubble + payload/push/motor stress, L2 router seams at 0.3-0.8, L3 speed changes and seams, L4mid seams at 4-6 m/s).

## Known limitations
- Cruise 6.2 -> 8.5 still holds ~6.9 m/s: a one-tick Stride guard trip (body rate 8.2 > 8.0) at the step. A command
  slew (4 m/s^2, `stride_retry.py --slew 4`) fixes it locally (8.61) and is under arena evaluation, not included here.
- Entering rubble at 8+ m/s: the guard detects it 0.2-0.5 s after entry and braking to < 4.5 m/s takes ~1 s;
  2/5 such local runs self-collide. No proprioceptive signal found that detects rubble earlier.
- Low-speed sideways (vy) and turn-in-place are weaker than Stride alone (spike600 ignores vy).
- Around 2 m/s spike600 drives: weaker on slick stairs with heavy payloads and to a shove right after a 0 -> 2 step.
- Stride drives above 2.5 m/s: mid-speed shoves are fine, but braking from 8.5 with shoves still falls ~half the time.

## Reproduce
```
# exact rebuild from the two inputs (verified: max action diff 0.0, deploy.yaml identical; TorchScript debug info stripped from the shipped file)
python -I router_f2/build/stride_retry.py router_f2/inputs/stride_v3 /tmp/stride_sw --step_warmup 75 --retry_s 0
python -I router_f2/build/lowspeed_router.py router_f2/inputs/spike600 /tmp/stride_sw out --amend --switch 2.0,2.5 --fade_s 0.2
```
Retraining spike600 and the arena: see `router_f2/README.md` and `arena/README.md`. Further back: v6w5 (the start of
the slow net's chain) in `legs_only/`, and Stride v3's training code in `stride_v3_training/`.
