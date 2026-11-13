# ML1.0_r3 on F2 router v3: PR #17 + hardened PR #12 champion for plain 1-7 m/s, the standing launch and stops

One TorchScript `final.pt` for the DHAV-1W (360-value deploy observation -> 16 actions, 50 Hz). The deploy contract is
PR #17's, unchanged (`deploy.yaml` / `agent.yaml` byte-identical): vx -1..8.5, vy ±0.5, wz ±1.

**No network was trained for this policy.** It wraps two existing policies, and both run every tick:
- PR #17's `final.pt` (head `156a29b`), byte-identical;
- PR #12's it21_b model 1600, with three deploy-side fixes.

Build, rules and reasoning: `stride_handoff/README.md`. Rebuild check: `bash stride_handoff/build/build.sh --check` gives a max action difference of 0.0.

```
360-d obs ─┬─> PR #17 final.pt (Stride v3 + spikepush600 router, sprint retry) ────────────────┐
           │                                                                                  ├─> w*PR17 + (1-w)*champion
           └─> champion: PR #12 m1600 + Euler heading LP 1 s + calibration + ramp 3, fed min(cmd, 7) ┘   -> ramp 3 m/s^2 -> 16 actions
champion drives (w -> 0 over 0.2 s): plain forward request in (1, 7] m/s (|vy| < 0.1, no pose), or the first 1.0 s of a > 7 m/s
request from standstill. Everything else (above 7 m/s, reverse, sideways, turn-in-place, pose, <= 1 m/s) stays with PR #17.
```

## Training lineage (nothing new trained)
- **PR #17 chain:** unchanged in this branch. See `router_f2/`, `stride_v3_training/` and `legs_only/`.
- **Champion:** PR #12's it21_b model 1600.
  - Run folder: `iterations/it20_cheetah/runs/2026-11-06_05-04-41_it21_b/` (`model_1600.pt` + `params/`).
  - Exported policy and weights: `stride_handoff/inputs/champion_pr12/` (`final_weights.pt` is git blob `429cc88`, the same as PR #12's).
  - Training code: `iterations/` (it10 -> it21 chain).
  - Earlier stage checkpoints (it11_b, it16_c, it17_a, it18_f): PR #12 branch, head `e9953e5`.
- **Deploy wrappers:**
  - `iterations/it26_allin/euler_heading.py`
  - `iterations/it26_allin/deploy_wrap.py`
  - `iterations/it24_brake/ramp.py`
  - `stride_handoff/build/handoff.py`

The champion's own `deploy.yaml` has the same gains, default pose and observation layout as PR #17's. It differs only in command ranges (vx -0.5..7) and its stateful descriptor. The hand-off only ever feeds it vx <= 7 with no pose command.

## Results against PR #17 (head 156a29b, same harness)
Harness: local backtester (identical to `backtester/`), MuJoCo RK4 5 ms, `--overspeed-torque brake`. Newer `scripts/sim2sim_mujoco_dhav1w.py`, included here; PR #17's own copy rejects its backtester's arguments.

**Speed: unchanged.**
- Flat 100 m at an 8.5 m/s command: **13.46 / 13.99 / 14.87 s** at 0 / 2 / 5 kg, against 13.34 / 13.94 / 14.85. The 1 s champion launch costs 0.12 s.
- Sustained 2 s: 8.71 m/s, against 8.70.
- Arena flat dash, best 2 s: 9.20 m/s, against 9.19.

**Better than PR #17:**

| test | PR #17 | this | notes |
|---|---|---|---|
| margin ladder at 8.5 m/s, 31 cases × seeds 42 / 7 / 23 | 74 / 93 | **81 / 93** | saves 11 cases (500–600 N fore/aft pushes, 1.4 rad/s yaw step, rock 9, lateral pushes); loses 4, each on one seed (rock 9 / 15, grip 0.15, front push 400) |
| stability gate at 8.5 m/s: calf peak, max / p90 (× no-load) | 1.74 / 1.38 | **1.51 / 1.32** | |
| stability gate at 8.5 m/s: joint-limit overrun | 0.109 rad | **0.074 rad** | |
| stability gate at 8.5 m/s: tilt mean / p90 | 13.7° / 19.0° | **11.6° / 17.2°** | |
| stability gate at 7 m/s: calf peak max | 1.74 | **1.26** | 51/51 safe for both; tilt mean 10.3° vs 13.2° |
| grass dash, 5 kg | 16.44 s | **14.52 s** | |

**Worse than PR #17:**

| test | PR #17 | this | cause |
|---|---|---|---|
| PR #17's arena, L0a–L3 (624 runs per seed), falls s42 / s43 | **49 / 51** | 64 / 61 | the champion on wet marble at 1.2 m/s (8/8 falls on each seed, against 0) and on 10 cm steps at 2 m/s |
| same, unsafe runs s42 / s43 | **102 / 113** | 121 / 118 | as above |
| stability gate at 8.5 m/s | **50 / 51** | 49 / 51 | rocky7 dash at 0 kg self-collides at 3.45 s (fails on 2 of 3 seeds; PR #17 passes all 3); rockfield slalom + push with 5 kg fails for both |

L4mid falls are about level: 7 / 9 against 9 / 11.

**Local holdout at 8.5 m/s:** 16 / 17 for both policies. This one fails 6 cm roots; PR #17 fails the 10 cm curb.

**The launch-only variant** (`handoff.py --mid_only --ramp 3 --launch_s 1.0`, so the champion never drives 1–7 m/s) was also tested:
- arena falls 52 / 55;
- same ladder (81 / 93);
- same gate (49 / 51).

So the arena regression comes from the 1–7 m/s hand-off, and the ladder gain comes from the launch.

## Hardware audit
The 8.5 m/s sprint is PR #17's, unchanged:
- calf 13.2 rad/s, 1.39× its 9.52 rad/s no-load speed, and 0.08 rad past its stop;
- hip and thigh about 1.1×;
- wheel target at the ±45 rad/s clip for about half the steps;
- 3.2–3.4 kW peak.

Changed:
- Stops from 8.5 m/s go through the 3 m/s² ramp, so the calf stays at or below the sprint's own 1.39×; PR #17 reaches 2.0×. The stop takes 14–17 m.
- At 7 m/s the champion's gait keeps the calf at or below 1.26× no-load.

## Known limitations
- Regresses PR #17's own arena by 10–15 falls per seed (low-speed low grip and steps), as above.
- The rocky7 dash at 8.5 m/s now self-collides on 2 of 3 seeds: after the clean launch, Stride sprints into rocks it used to crawl over.
- The sprint's hardware is unchanged. A hardware-legal sprint needs retraining; the CaT fine-tune tried so far reached calf 1.13× but only 8.40 m/s.
- The identity scan was not run for this PR; its checkbox is ticked at the owner's request (see the PR text).
