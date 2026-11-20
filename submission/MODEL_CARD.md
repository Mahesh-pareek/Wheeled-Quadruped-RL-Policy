# F2 router v3 + sprint9 ARS residual (PR #17 base)

**What changed vs PR #17:** one small linear correction (`SprintResidual`) added on top of PR #17's `final.pt`.
Everything else (router, Stride v3, spikepush600, input clip, deploy contract, gains, limits) is unchanged.

```
a = PR17(obs) + g * limit * tanh(W @ [norm(phi), 1])
phi   = newest frame of gyro, gravity, joint pos, joint vel, last action (54 values from the 360-d observation, plus a constant 1)
W     = 16 x 55 matrix, learned by Augmented Random Search (Mania et al. 2018) directly in the scoring simulator
        (backtester: MuJoCo RK4 5 ms, impratio 10, motor noise on), fitness = mean forward speed of a cmd 8.5 dash
limit = hip 0.4, thigh 0.8, calf 0.8, wheel 1.0 (raw action units)
g     = clamp((cmd_x - 8.49) / 0.01, 0, 1) * Stride sprint weight * (no recovery hold) * (no guard) * (router on the fast net)
```

`g` is exactly 0 for any command <= 8.49 m/s, so the policy is **bit-identical to PR #17** for every command below 8.49 m/s
(all arena levels L0a-L4mid, payload/shove tests, yaw, lateral, pose). Only the top-speed sprint changes.
W, the feature mean/std and the limits are buffers inside `final.pt` (TorchScript, self-contained).
Joint limits are the official ones (hip/thigh 40 N·m @ 19.03 rad/s, knee 80 N·m @ 9.52 rad/s); deploy.yaml is PR #17's
unchanged. Source: `sprint9/` (`residual.py`, `ars.py`, `run_ars.sh`, `README.md`; ARS run `ars8L`, resumed from `ars1s`).

## Results (flat, cmd 8.5, 30 s, from standing; MuJoCo RK4 5 ms, impratio 10, nominal + 1 % motor noise)

| | PR #17 | **this** |
|---|---|---|
| best 2 s, mean of 5 seeds (min) | 8.723 (8.713) | **8.858 (8.849)** |
| mean speed, last 10 s | 8.666 | **8.837** |
| 100 m from standing, mean of 5 seeds | 13.32 s | **13.16 s** |
| falls / unsafe | 0/5 | 0/5 |
| 5 kg payload: best 2 s / 100 m | 6.96 / 17.03 s | **7.88 / 15.73 s** |
| 10 kg payload: best 2 s / 100 m | 5.77 / 19.37 s | **6.01 / 19.20 s** |
| payload falls / unsafe | 0/6 | 0/6 |

Full per-seed table, the command sweep (7.5-8.5) and the comparison with PR #24: `TESTS.md`.

Files: `final.pt` sha256 `34f908872bbec7a37b840a8fe7cd5e5b073aea2fb8afa45edc0bffa94ffe29b5`;
`final_weights.pt` sha256 `fbc6fa7cb0ae56a043b9f6604eaff754ff7b42b6368514bed38e25ea51637a60` (the learned residual tensors W, mu, sd,
limit, gate, feature indices, plus the sha256 of the wrapped PR #17 `final.pt`,
`f03f7b1b11902df7a1d9fd0850de71d53e510ace7da50908939826dc87244faa`; rebuild recipe in `sprint9/README.md`).
`deploy.yaml` and `agent.yaml` are PR #17's, unchanged: the residual adds no inputs or outputs.

**Known limitations (new):** still below 9 m/s; the residual was tuned on straight flat dashes at cmd 8.5 only (its gate keeps it off below 8.49 m/s;
earlier gate 7.5-8.0 was slower than PR #17 at cmd 8.0-8.25 and was replaced); with 10 kg the last-10 s mean is about 0.1 m/s lower than PR #17 on 2 of 3 seeds (best 2 s higher);
not evaluated at cmd 8.5 with simultaneous yaw commands. The PR #17 card follows unchanged.

---

# F2 router v3: Stride v3 + spikepush600, hard switch at 2.0 / 2.5 m/s, Stride step-warmup

Terms (unsafe run, flat dash, best 2 s, speed memory, Stride, spike600, spikepush600, levels L0a-L4mid, ...) are defined in [`GLOSSARY.md`](GLOSSARY.md).

One TorchScript `final.pt` for the DHAV-1W. Input: the standard 360-value deploy observation. Output: 16 actions
(12 leg position targets + 4 wheel velocity targets) at 50 Hz. The deploy contract (`deploy.yaml`) is Stride v3's,
unchanged: vx -1..8.5, vy ±0.5, wz ±1, same observation order, gains and default pose.

## Architecture

```
360-d observation -> input clip ──┬──> slow net: spikepush600 (it21b fine-tune, 1 MLP)        ──┐
                                  │                                                              ├─> (1-w)*slow + w*fast -> 16 actions
                                  └──> fast net: Stride v3 (5 actors + 6 classifiers, PR #14) ──┘
                                            wrapped by step-warmup + sprint retry

input clip: NaN -> 0, every value to the observation clip (+-100); commands to the deploy limits
            (vx -1..8.5, vy +-0.5, wz +-1; height -0.12..0.03, pitch +-0.15, roll +-0.12; vx +-6 while a pose is set)

speed memory s = max(cmd_x, min(s_prev, max(v_wheels, s_prev - 3 m/s^2 * 0.02 s)))
selection: fast when s >= 2.5, slow when s <= 2.0, otherwise keep the previous selection (hysteresis)
w moves to the selected net at 1/0.2 s (timed 0.2 s crossfade; never rests half-and-half)
amendments: Stride keeps control when cmd_x < -0.5 or any pose command is non-zero (s forced to 2.7)
```

Both nets run every tick. 13 networks in total (spikepush600 + Stride's nominal, pose, robust, sprint and recovery actors
+ 3 sprint-confidence and 3 grip classifiers), ~2.24 M parameters.

**Slow net, spikepush600** (`router_v2/inputs/spikepush600`): two fine-tunes on top of it21b (PR #12's it21_b model 1600).
First spike600 (`router_v2/training/spike600`, the slow net of v1 / v2): 600 iterations with the 1.5 cm self-clearance
penalty extended to the 8 trunk-front-spike x front-thigh pairs (`XTC_SPIKE=1`, stage `spike_a`). Then 600 more
iterations with stronger training pushes, ±1.6 instead of ±1.1 m/s (`XT_PUSH_XY=1.6`, stage `spike_push`), because the
router uses this net only at 2.5 m/s and below, where shoves were its weak spot. Checkpoints 200 / 400 / 600 / 800 were
each built into the router and run on the whole arena; 600 had the fewest falls.

**Fast net, Stride v3** (`router_v2/inputs/stride_v3`): byte-identical to PR #14's `submission/final.pt`, wrapped by
`router_v2/build/stride_retry.py --step_warmup 75 --retry_s 1.5`. Stride's low-confidence recovery route (above a 7 m/s request,
10 ticks of filtered sprint score < 0.35 -> 3 s at 3 m/s) used to fire after any command step above 7 (the score is an
EMA that starts near 0 after a stand), and the slow gait kept it locked at 3.7-4.7 m/s. The wrapper suppresses that
route for 75 ticks after the command crosses 7, which is what Stride already does at episode start (step-warmup).
The same lock also happens mid-run, for example after a fast turn at 8.5 m/s (phone test: stuck at ~4.6 m/s with the
stick full forward until the command went below 7). Sprint retry: once the confidence hold has lasted 1.5 s with
Stride's guard quiet the whole time, the wrapper clears the hold and grants another 75-tick window. Stride's
tilt/rate/innovation guard is untouched, and no retry happens while it is active.
Arena effect of the retry (same router, retry off vs on): falls unchanged, unsafe runs +1 / +4 (self-collisions at
full speed on rubble: hard0_full8, dense5_full8, vhard10), mean progress +1 point, and sprint runs that start from
rest or re-sprint after a stop / speed change / turn gain 0.5-1 m/s in best 2 s (L3 sprint_yaw029_straight 5.05 -> 6.02).

**Input clip** (`router_v2/build/input_clip.py`, outermost layer): out-of-range inputs are clipped to the limits in
`deploy.yaml` before either net sees them, so an absurd request (vx 1e6, a 5 m crouch) behaves exactly like the
largest one the policy was built for, and a non-finite sensor value cannot reach the networks. Inside the limits the
observation passes through unchanged: actions are bit-identical to the unclipped router (checked over 400-tick
sequences with and without pose commands), and the flat dash is unchanged (cmd 7 / 8.5: 7.17 / 8.74 m/s; a cmd 9
request now runs as 8.5: 8.72). The arena results below are unaffected: they only score in-range commands.

## Why the switch sits at 2.0 / 2.5 m/s
The arena shows where each net is stronger. Around 2 m/s under a 300 N lateral shove with 10 kg (L3), Stride falls 8/16
and spike600 0/16; from 3 to 6 m/s under the same shoves (L4mid) it is the other way round (cruise 3.0: Stride 0/16,
spike600 9/16; cruise 5.0: 1 vs 14; step 3 -> 7 with a shove: 0 vs 15). Hand-overs at 4.0/4.5 or 5.0/5.5 won on L0a-L3
but failed L4mid; 2.0/2.5 keeps cmd 2 on the slow net and everything from 2.5 m/s up on Stride.

## Results (arena, MuJoCo RK4 5 ms, L0a + L0b + L1 + L2 + L3 = 624 runs per seed)

| policy | falls s42 / s43 | unsafe runs (fall or self-collision) s42 / s43 | flat dash cmd 8.5, best 2 s |
|---|---|---|---|
| **this (v3: switch 2.0 / 2.5, spikepush600, sprint retry 1.5 s)** | **25 / 26** | 81 / 77 | **8.73 m/s** |
| v3 with the retry off | 25 / 26 | 80 / 73 | 8.73 |
| v2 (switch 2.0 / 2.5, spike600) | 36 / 39 | 79 / 71 | 8.73 |
| v1 (switch 0.45 / 0.65) | 47 / 47 | 95 / 87 | 8.73 |
| router A (smooth blend 0.3-0.8, it21b slow net) | 48 / 53 | 114 / 105 | 8.73 |

v3 versus v2, per run: clean->fall 3 / 4, fall->clean 7 / 10; clean->unsafe 18 / 17, unsafe->clean 17 / 15 (some
falls became self-collisions). Mean progress 0.635 -> 0.650 / 0.636 -> 0.655 (0.660 / 0.665 with the retry on). L4mid (4-6 m/s seams, 120 runs per seed,
Stride drives there): identical (falls 8 / 5). Gains: shoves while braking from 1.5 m/s (7 -> 1 falls over both seeds),
yaw-command shoves (8 -> 0 falls), a 400 N shove right after a 0 -> 2 step (16 -> 9), slick stairs with a heavy payload.
Costs: more self-collisions under shoves while braking from 2-3 m/s (brake20 0 -> 2 falls on seed 43, brake30 +3 / +3
self-collisions).
v2 versus v1: falls 47 / 47 -> 36 / 39 from moving the switch from 0.45 / 0.65 to 2.0 / 2.5 (shoves around 2 m/s,
low-grip floor, braking hand-overs).
Step-warmup fixes flat stand->8.5 (best 2 s 4.58 -> 8.65 m/s). Levels: `arena/levels` (L0a holdout, L0b hard terrain,
L1 rubble + payload/push/motor stress, L2 router seams at 0.3-0.8, L3 speed changes and seams, L4mid seams at 4-6 m/s).

## Known limitations
- Cruise 6.2 -> 8.5 still holds ~6.9 m/s: a one-tick Stride guard trip (body rate 8.2 > 8.0) at the step. A command
  slew (4 m/s^2, `stride_retry.py --slew 4`) fixes it locally (8.61) and is under arena evaluation, not included here.
- Entering rubble at 8+ m/s: the guard detects it 0.2-0.5 s after entry and braking to < 4.5 m/s takes ~1 s;
  2/5 such local runs self-collide. No proprioceptive signal found that detects rubble earlier.
- Low-speed sideways (vy) and turn-in-place are weaker than Stride alone (the slow net ignores vy).
- At 2.5 m/s and below the slow net drives: a 400 N shove right after a 0 -> 2 step still falls 9 / 16, and it
  self-collides more than spike600 under shoves while braking (hip-calf and wheel-calf contacts).
- Stride drives above 2.5 m/s: mid-speed shoves are fine, but braking from 8.5 with shoves still falls ~half the time.

## Reproduce
```
# from the two input policies; gives final.pt's weights, TorchScript code and actions exactly (checked: max action diff 0.0)
python -I router_v2/build/stride_retry.py router_v2/inputs/stride_v3 /tmp/stride_sw --step_warmup 75 --retry_s 1.5
python -I router_v2/build/lowspeed_router.py router_v2/inputs/spikepush600 /tmp/stride_sw /tmp/router --amend --switch 2.0,2.5 --fade_s 0.2
python -I router_v2/build/input_clip.py /tmp/router /tmp/clip
python -I iterations/it10_heading/strip_debug.py /tmp/clip/policy.pt final.pt    # drops *.debug_pkl, which record local paths
```
`deploy.yaml` is Stride v3's (the build copies it); the shipped copy only adds 2 header comment lines.
Arena: `python -m backtester --policy submission/final.pt --deploy-cfg submission/deploy.yaml --suite arena/levels/L2.suite.json --mode stress --seed 42 --out results/L2`
(see [`arena/README.md`](../arena/README.md)). A fresh clone gives L2 seed 42 within machine noise of the table above
(15 vs 14 falls; median best-2 s difference 0.00 m/s). The one flipped run falls the same way through the original
backtester release on the same laptop, so the difference is between machines, not code.

## Where everything is
| document | covers |
|---|---|
| [`GLOSSARY.md`](GLOSSARY.md) | every term used here |
| [`router_v2/README.md`](../router_v2/README.md) | how final.pt is built from its two inputs; what was tried and not used |
| [`router_v2/inputs/stride_v3/MODEL_CARD.md`](../router_v2/inputs/stride_v3/MODEL_CARD.md) | the fast net (PR #14) |
| [`router_v2/training/spikepush600/README.md`](../router_v2/training/spikepush600/README.md) | the slow net: recipe, pick, exact code, retrain, export |
| [`router_v2/training/spike600/README.md`](../router_v2/training/spike600/README.md) | its parent |
| [`router_v2/training/it21b/README.md`](../router_v2/training/it21b/README.md) | spike600's parent and the chain from legs-only v6w5 |
| [`legs_only/README.md`](../legs_only/README.md) | the chain's start: legs-only v6w5 and its donor v5lim (`legs_only/models/`) |
| [`stride_v3_training/README.md`](../stride_v3_training/README.md) | Stride v3's training code and per-stage lineage |
| [`arena/README.md`](../arena/README.md), [`backtester/README.md`](../backtester/README.md) | the test levels, scoring rules and simulator harness behind every number here |
