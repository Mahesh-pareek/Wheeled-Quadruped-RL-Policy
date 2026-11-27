# stride-ensemble/version-1: command-routed ensemble (forward + sideways + spin)

## What it is

One TorchScript `final.pt` (360 in / 16 out, 50 Hz) holding three frozen policies and a rule-based router:

| expert | policy | role |
|---|---|---|
| forward | stride-cpg/version-1 sprint actor (PR #29) | fast, safe forward motion and standing |
| lateral | stride-locked-gate_v2 `lk_free` model_2950 (team iteration, 26 Nov) | moving sideways |
| spin | stride-locked-bench_v2 `bk_free` model_2850 (team iteration, 26 Nov; trained on the measured motor curve) | turning in place |

```
360-value observation
  -> router on the newest velocity command (vx, vy, wz)   -> mode: forward | lateral | spin  (with hysteresis)
  -> all three experts run every step (each keeps its heading filters / CPG oscillators current)
     lateral and spin see the observation re-expressed in their own rear-leg default pose
  -> expert weights ramp to the chosen mode over 0.2 s; output = weighted mix of their joint targets
  -> 16 actions (12 leg position targets, 4 wheel velocities) in stride-cpg's contract
```

**Router** (`iterations/stride_ensemble/build.py`):

| mode | enter | leave |
|---|---|---|
| lateral | \|vx\| < 1.0 and \|vy\| >= 0.15 | \|vy\| < 0.08 or \|vx\| > 1.3 |
| spin | \|vx\| < 1.0 and \|wz\| >= 0.30 and \|vy\| < 0.15 | \|wz\| < 0.15, \|vx\| > 1.3 or \|vy\| >= 0.15 |
| forward | everything else (including standing still) | |

**Contracts.** The three experts share observation terms, scales, clips, the 6-frame term-major history and action
scales (legs 0.125 / 0.25 / 0.25, wheel 10). Only the default pose differs: rear thigh / calf 0.65 / -1.44 for the
forward expert, 0.87 / -1.37528 for stride-locked. The wrapper adds the difference to those experts' joint_pos_rel and
last_action columns (all six frames) and converts their actions back, so every expert sees exactly its training
contract. Under a pure forward, sideways or spin command the ensemble's output equals that expert's (max difference
0.0; `scripts/stride_ensemble/verify_ensemble.py`).

## Lineage

| expert | chain (all in `runs/`) | final checkpoint sha256 |
|---|---|---|
| forward | `stride-cpg_v1/2026-11-27_03-35-56_s0_base` model_200 -> resumed `04-34-31_s0_base` model_2999 -> warm start `08-17-10_sprint` **model_1999** | `2487ef6cd9d77689...` |
| lateral | `stride-locked-gate_v2/...lk_locked` 2950 -> 2999 -> `lk_free` 750 -> 1750 -> **2950** | `9e05a1cd10ee79c6...` |
| spin | `stride-locked-bench_v2/...bk_locked` 2850 -> 2999 -> `bk_free` 2200 -> 2400 -> **2850** | `1a7b709658c3db87...` |

Forward expert method: `iterations/stride_cpg` (CPG action space, measured o40 leg curve, grid curriculum, realism;
its training code is in `iterations/stride_cpg`, `iterations/stride_control` and `scripts/stride_cpg`, as in PR #29).
Sideways / spin method: `experts/stride_locked/README.md` and
`experts/stride_locked/code/`. Packages: `experts/packages/<expert>/` (debug members removed, actions unchanged).

`final.pt` sha256 is printed by `verify_ensemble.py`; `final_weights.pt` holds the three final checkpoints' actor and
critic weights (optimizer states dropped) and the router settings (`ensemble.json`).

`deploy.yaml` = `derive_contract()` of the forward run's `params/deploy.yaml` (as in PR #29) with `policy_state`
describing the ensemble; `agent.yaml` = the forward run's, byte for byte. `verify_ensemble.py` checks both.

## Evaluation (28 Nov 2026, laptop, organisers' evaluator physics via DriveLab, 0.5 ms substeps)

Scored with the team scoring platform (quick suite + manoeuvre suite + a hand-over sequence, realistic sensing for
manoeuvres). Evaluator motor model unless noted.

| | ensemble v1 | forward expert alone | lateral expert alone | spin expert alone |
|---|---|---|---|---|
| overall score / gates passed | **75.8 / 11 of 14** | 53.4 / 5 of 14 | 68.0 / 8 of 14 | 70.3 / 9 of 14 |
| 100 m flat ideal / realistic | 18.0 / 18.1 s | 18.0 / 18.1 s | 31.5 / 32.6 s | 21.0 / 31.8 s |
| top speed | 6.05 m/s | 6.05 | 3.25 | 5.06 |
| 250 N push / grass field | 18.1 / 28.8 s | same | 26.9 s / fall | 21.4 s / fall |
| sideways 0.5 m/s: RMS error, achieved | 0.027 m/s, 95 % | 0.50, 4 % | 0.027, 95 % | 0.047, 91 % |
| spin 1.0 rad/s: RMS error, achieved | 0.067 rad/s, 96 % | 0.42, 59 % | 0.067, 94 % | 0.067, 96 % |
| falls / self-contacts over the suite | 0 / 0 | 0 / 0 | 1 / 0 | 1 / 0 |

Motor load on the flat 100 m dash (the forward expert drives it): thigh peak 40 N m (100 %), knee peak 72 N m (90 %),
9.3 % of the time at a leg torque limit, 0.44 % of the time above the measured o40 curve, knee peak speed 0.90 of its
12.15 rad/s zero-torque speed, wheels above 40 rad/s 34 % of the time, peak power 1.10 kW, 13.1 kJ per 100 m.

Command-sweep video (PR #33's `generate_video_clips.py`, 10 s per command): forward 1-7 m/s reaches 0.99 / 2.11 /
3.32 / 4.68 / 5.76 / 5.85 / 5.85 m/s; sideways 0.25 / 0.5 m/s reaches 0.251 / 0.49; yaw 0.5 / 1.0 rad/s reaches
0.38 / 0.97. No falls.

## Known limitations

- **The forward expert's knees hit their hard stops at speed** (about 10-11 rad/s on the evaluator motor, 12-19 rad/s on
  the measured curve). All three failed gates (250 N push, grass, the sprint inside the hand-over sequence) are this.
  With the measured motor curve the ensemble is faster (16.5 s) but fails 7 of 14 gates and falls on grass.
- **Forward motion is not smooth**: the forward expert's joint targets move about 0.12-0.15 rad per 20 ms step and the
  body rolls at more than 1 rad/s; about half of a dash is on at most one loaded wheel. It overshoots mid-range speed
  commands (4 -> 4.7, 5 -> 5.8 m/s) and tops out near 5.85 m/s.
- Slow spins are weaker than fast ones (0.5 rad/s reaches 76 %).
- The router is hand-written; commands mixing forward speed above 1 m/s with sideways or yaw use the forward expert.
- Hand-overs blend joint targets of different gaits for 0.2 s; measured target jumps around them (0.12-0.21 rad per
  step) are no larger than inside the experts' own gaits, but they have not been tested on hardware.
- One seed per condition; no real-robot test.
