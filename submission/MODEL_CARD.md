# IDH gallop on Speed bands v3 (PR #37)

**This submission is PR #37's package with one net changed: `policy/nets/gallop.pt` is the gallop fine-tuned with the
Intrinsic Dynamics Head (IDH).** The other 13 nets, the router, `deploy.yaml` (command range vx -1.0 to 8.5 m/s,
vy +-0.5, yaw +-1.0) and the parameter count (2,958,726) are #37's, unchanged.

## What changed

- **Start:** #37's gallop, stage 13 (`gallop_chain/stages/13_pushes_1p6_exported_gallop`).
- **IDH (training only):** a 128 -> 16 head on the actor's last hidden layer predicts each joint's normalised motor
  torque; auxiliary loss 0.1 for the first 10 iterations, then 3e-3; dynamics penalty fixed at 2 % of mean |reward|.
  The head is stored under the checkpoint key `idh` and is not exported. Code: `iterations/stability/idh.py`.
- **Curriculum** (`scripts/stability/arms.sh`, arm `IDH`, net `gallop`; 4096 envs, the gallop's own stage-13 settings):
  - S14, 1200 iterations: the gallop's own environment with IDH on.
  - S15, 2400 iterations: + terrain mix (slopes to 20 deg, waves, Perlin ground, stairs to 12 cm, 3-10 cm obstacles,
    ledges to 0.5 m) and one of nine ground materials on 60 % of resets.
  - S16, stopped at iteration 1400 of 2400: + 2.0 m/s pushes, 35 % low-grip resets, motors down to 0.8.
- `submission/final_weights.pt` is S16 `model_1400.pt`; `submission/agent.yaml` is that run's.
- Exported as #37 exported its gallop: `make_submission.py --sym 0 --vx 8.5`, then `policy/hip_clamp.py ... 25`.

## Results (DriveLab 100 m dashes at 7 m/s, 6 worlds x 0 and 10 kg, one seed each)

| | #37 shipped | IDH (this) | Same training without IDH |
|---|---|---|---|
| Finished | 10/12 | **12/12** | 12/12 |
| Grass with holes, 0 kg / 10 kg | flips at 47 m / flips at 47 m | **24.0 s / 28.8 s** | 25.9 s / 28.9 s |
| Mean 100 m time | 26.8 s | **25.2 s** | 26.6 s |
| Mean worst tilt | 40.4 deg | **14.8 deg** | 17.9 deg |
| Self-collisions | 2 | **0** | 0 |

Most of the gain over #37 comes from the extra terrain training; IDH adds a smaller further reduction in tilt and time.
At 8 m/s #37's router hands control to the sprint net, so those runs are identical to #37. Not yet run: PR #41's G2
suite on this exact file, more seeds.

---

# Model card: speed bands v3 (`final.pt`)

Speed bands v2 with three networks replaced by sideways-tracking versions, the slow band widened, and the torque clamp removed.

1. **Sideways-tracking gallop.** `policy/nets/gallop.pt` is the gallop chain's stages 04-13 re-run from the same stage 03 checkpoint with the sideways-velocity reward raised (`gallop_chain/stages/`, sideways code in `gallop_chain/sideways_retrain/`). Every other setting of each stage is the original's.
2. **Sideways-tracking slow net, used up to 2.5 m/s.** `policy/nets/slow_calm.pt` is the slow-net lineage re-run with sideways tracking (`outer_policy_training/slow_net_sideways/`). It rolls on its wheels at 1-2 m/s and sidesteps from a standstill. The slow band now runs to 2.5 m/s (gallop from 2.5, hand-back below 2.2; Stride above 3.0 when the gallop is not driving), so the slow net drives at 2 m/s instead of the gallop.
3. **Gallop up to 7 m/s, then the gallop-trained sprint net.** Stride's nominal slot holds the sideways gallop (`stride_nominal_net` in `policy/tree.py`), so above the gallop band the gallop keeps driving up to 7 m/s; Stride then blends it through its robust net into `policy/nets/stride_sprint.pt` between 7 and 7.5 m/s. The sprint net is Stride v3's sprint recipe started from the sideways gallop, then 2000 more iterations with the calf free of the torque and joint-limit penalties (`outer_policy_training/gallop_sprint/`). Its confidence gate and Stride's recovery expert are off. Stride's nominal slot also takes reverse commands, so the gallop drives in reverse too.
4. **No torque clamp.** The networks' PD targets go to the actuators unchanged. `{"clamp_on": true}` in `policy/tree.py` puts v2's clamp back (with braking mirrored and wheels at 0.9 of the simulator's law).

All three new networks hold the hip side joints to ±25° around the default (`policy/hip_clamp.py`, applied at export).

| commanded speed | policy that drives |
|---|---|
| below 2.5 m/s | **outer**: the slow nets (calm, and the shove net during shoves) with the brake ramp |
| 2.5 to 6.5 m/s | **gallop** |
| above 6.5 m/s | **outer**: the gallop again up to 7 (in Stride's nominal slot), blended into the gallop-trained sprint net from 7 to 7.5, the sprint net above |

## Interface
- **Input:** the stock 360-value deploy observation (`deploy.yaml`), 50 Hz. `deploy.yaml` is byte-identical to v2's.
- **Output:** 16 actions (12 leg joints, 4 wheels).
- **Commands:** vx -1..8.5 m/s, vy ±0.5 m/s, wz ±1 rad/s, plus the pose commands.
- **Internal state:** heading filters in every actor and the switching blocks' timers, so `final.pt` must be called once per control step; `reset()` resets all of it.
- **Size:** 2.96 M parameters, 12 MB; the same number and shapes of networks as v2.

## Evaluation
The arena and top-speed numbers below were measured with Stride's own nominal net in its nominal slot. `{"stride_nominal_net": "stride_nominal"}` rebuilds that earlier file exactly. The 6-7 m/s numbers for this file are given below.

Same arena as v2's card: 28 suites at seeds 42 and 43, 4,640 runs per policy, MuJoCo RK4 at the standard 5 ms step. Unsafe run = a fall (tilt over 70°) or any two parts touching.

| policy | motors | falls | self-collisions | unsafe runs | progress | flat sprint: mean / best 2 s |
|---|---|---|---|---|---|---|
| **v3** | simulator | 383 | 544 | 925 | 0.681 | 6.71 / 7.58 m/s |
| v2 | simulator | 150 | 390 | 539 | 0.683 | 7.28 / 8.47 m/s |
| **v3** | measured curve | 263 | 575 | 837 | 0.703 | 6.84 / 8.26 m/s |
| v2 | measured curve | 74 | 482 | 554 | 0.702 | 6.69 / 8.40 m/s |

v3 has more falls and unsafe runs than v2 on both motor models, with the same progress. Its mean flat sprint is faster than v2's on measured motors (6.84 vs 6.69 m/s) and slower on simulator motors (6.71 vs 7.28 m/s).

**Slow band** (10 s runs, simulator motors, friction 0.4 and 0.2, no falls):

| command (vx, vy) | vx | vy | body height |
|---|---|---|---|
| (1, 0) | 1.12 | 0 | 0.46 m, rolling on the wheels |
| (2, 0) | 1.81 | 0 | 0.46 m, rolling |
| (0, 0.5) | 0.01-0.03 | 0.48-0.52 | 0.44-0.46 m |
| (1, 0.5) | 1.24-1.26 | 0.57-0.59 | |
| (2, 0.5) | 2.17-2.18 | 0.62-0.63 | |

v2 does not move at (0, 0.5).

**Top speed** (20 s at cmd 8.5, best 2 s): 6.9 m/s on simulator motors, 7.9 m/s on measured motors (v2: 8.29 / 7.24). That was with Stride's nominal net at 6.5-7 and the sprint net from 7.5.

**6-7 m/s, this file** (simulator motors, friction 0.4, mean over a 10 s run from standstill, no falls): cmd 6.0 6.01, 6.5 6.39, 6.8 6.31, 7.0 6.47 m/s. With the sprint net taking over at 7.0 instead, cmd 7.0 gave 5.28.

## Known limitations
- **Less safe than v2** in the arena (table above).
- **No torque limit.** Without the clamp the calves ask for up to 170-180 N·m in spikes at a sprint (p95 61-65 N·m); the calf motor peaks at about 77 N·m.
- **Top speed on simulator motors** is about 1.4 m/s below v2's.
- **Reverse is driven by the gallop,** which trained only down to -0.5 m/s.
- **The sprint net drifts sideways** at full speed (vy about -0.4 m/s on simulator motors, up to -1.0 on measured motors).
- **At a 2.5 m/s command** the gallop takes over and steps; the slow net rolls only below that.
- **The shove net (hh400) is v2's.** It was not retrained with sideways tracking.
- **Not run yet** for this build: the organisers' realism battery and the repo speed battery.
- **Sim only.** Nothing here has run on the real robot.

## Checksums (sha256)
- `final.pt`: `21b083ae3c59cb2d7ed3694c9529c7579d1bf808ff23f1a2a9a502bfb23b7319`. `python -I policy/build.py <out> --check submission/final.pt` rebuilds it from `policy/nets/` with max action difference 0 over 3,072 stateful steps.
- `final_weights.pt`: `fd636ec7d34f73bce0a758d7f0bb3c7c55eda0e297a450181aaa0f1c8d264602`, the sideways gallop's raw checkpoint (`gallop_chain/stages/13_pushes_1p6_exported_gallop`, `model_2400`).
