# F2 router v1: Stride v3 + spike600, hard switch, Stride step-warmup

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
selection: fast when s >= 0.65, slow when s <= 0.45, otherwise keep the previous selection (hysteresis)
w moves to the selected net at 1/0.2 s (timed 0.2 s crossfade; never rests half-and-half)
amendments: Stride keeps control when cmd_x < -0.5 or any pose command is non-zero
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

## Results (arena, MuJoCo RK4 5 ms, 4 levels = 480 runs per seed)

| policy | falls s42 / s43 | unsafe runs (fall or self-collision) s42 / s43 | flat dash cmd 8.5, best 2 s |
|---|---|---|---|
| **this (F2 + spike600 + step-warmup)** | **24 / 25** | **63 / 56** | **8.73 m/s** |
| router A (smooth blend, it21b slow net) | 29 / 33 | 76 / 74 | 8.73 |
| Stride v3 alone | — | 96 (s42) | 8.73 |
| spike600 alone (deploy limit 7.0) | 32 / 33 | 45 / 47 | 6.54 |

Versus router A, per case: strict clean->fall 1 / 0, fall->clean 4 / 8; clean->unsafe 2 / 0, unsafe->clean 15 / 18.
Progress on cmd >= 2 runs unchanged. Step-warmup is arena-neutral (identical on all 960 cases) and fixes flat
stand->8.5 (best 2 s 4.58 -> 8.65 m/s, laptop backtester). Levels: `arena/levels` (L0a holdout, L0b hard terrain,
L1 rubble + payload/push/motor stress, L2 router seams; L3 speed-change level added, not yet scored).

## Known limitations
- Cruise 6.2 -> 8.5 still holds ~6.9 m/s: a one-tick Stride guard trip (body rate 8.2 > 8.0) at the step. A command
  slew (4 m/s^2, `stride_retry.py --slew 4`) fixes it locally (8.61) and is under arena evaluation, not included here.
- Entering rubble at 8+ m/s: the guard detects it 0.2-0.5 s after entry and braking to < 4.5 m/s takes ~1 s;
  2/5 such local runs self-collide. No proprioceptive signal found that detects rubble earlier.
- Low-speed sideways (vy) and turn-in-place are weaker than Stride alone (spike600 ignores vy).
- Down-switch seam: braking through 0.45 (handover_brake) is where the remaining router falls are.

## Reproduce
```
# exact rebuild from the two inputs (verified: max action diff 0.0, deploy.yaml identical)
python -I router_f2/build/stride_retry.py router_f2/inputs/stride_v3 /tmp/stride_sw --step_warmup 75 --retry_s 0
python -I router_f2/build/lowspeed_router.py router_f2/inputs/spike600 /tmp/stride_sw out --amend --switch 0.45,0.65 --fade_s 0.2
```
Retraining spike600 and the arena: see `router_f2/README.md` and `arena/README.md`.
