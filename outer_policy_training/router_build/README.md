# router_build: how `submission/final.pt` is built, and the slow net's training

`final.pt` is the F2 router v3 described in [`submission/MODEL_CARD.md`](../submission/MODEL_CARD.md). This folder is an
intermediate stage: nothing here is shipped on its own. It holds the three wrapper scripts that combined the two input
policies, and the slow net's training checkpoints with their exact code. The two input networks are stored once, in
`policy/nets/`: `slow_calm.pt` is spikepush600 (byte-identical), and Stride v3 is split into its 11 networks
(`stride_*.pt`). To run the build below, first put them back (the first line restores the yamls and model card, stored once in `stride_v3/submission/`):
```
bash ../scripts/restore_copies.sh outer_policy_training/router_build/
cp ../policy/nets/slow_calm.pt router_build/inputs/spikepush600/policy.pt
python -I ../policy/split_stride.py join ../policy/nets router_build/inputs/stride_v3/policy.pt   # same actions as the release
```

## Build
None of the steps trains anything; they combine already-exported TorchScript policies:
```
inputs/stride_v3/policy.pt ──> stride_retry.py ──┐
                                                 ├─> lowspeed_router.py ──> input_clip.py ──> strip_debug.py ──> final.pt
inputs/spikepush600/policy.pt ───────────────────┘
        ▲ export (make_submission.py)
../slow_net/05_pushes_1p6_exported_slow_calm (model_600.pt, not stored) ◄── ../slow_net/04_spike_thigh_clearance ◄── ../slow_net/03_wheels_heading_sprint_chain ◄── ../slow_net/02_legs_only_no_veering
```
From the repo root:
```
python -I router_build/build/stride_retry.py router_build/inputs/stride_v3 /tmp/stride_sw --step_warmup 75 --retry_s 1.5
python -I router_build/build/lowspeed_router.py router_build/inputs/spikepush600 /tmp/stride_sw /tmp/router --amend --switch 2.0,2.5 --fade_s 0.2
python -I router_build/build/input_clip.py /tmp/router /tmp/clip
python -I iterations/it10_heading/strip_debug.py /tmp/clip/policy.pt final.pt      # drops *.debug_pkl (they record local paths)
cp /tmp/clip/deploy.yaml /tmp/clip/agent.yaml .
```
With the released Stride file this gave the F2 router's shipped file's weights, TorchScript code and actions exactly
(checked over 600 steps, commands 0-8.5 m/s and out-of-range); with the joined Stride the actions are the same. Only the .pt archive's bytes (and so its md5) change with the build time.

| step | what it does |
|---|---|
| `build/stride_retry.py` | wraps Stride v3. For 75 ticks after the command crosses above 7 m/s it suppresses Stride's low-confidence recovery route (which otherwise locks the robot at 3-4.7 m/s), and a confidence hold that lasts 1.5 s with Stride's guard quiet is cleared and retried. Defaults are the shipped values. |
| `build/lowspeed_router.py` | runs both nets every tick. Speed memory, hard switch with hysteresis (fast net from 2.5 m/s, slow net at 2.0 m/s and below), 0.2 s crossfade. `--amend`: reverse and pose commands always go to Stride. Checks that the two deploy contracts match and copies Stride's `deploy.yaml` / `agent.yaml`. |
| `build/input_clip.py` | clips NaN / inf / out-of-range inputs to the limits in `deploy.yaml`; actions inside the limits are unchanged. |

## Folders
| path | what |
|---|---|
| `inputs/stride_v3/` | the fast net's yamls and model card (stored once in `stride_v3/submission/`, put back by `scripts/restore_copies.sh`). The released network (`submission/final.pt` on the `stride-control/version-3_2026-11-11_02-04-57` branch, md5 913ed761) is stored split in `policy/nets/stride_*.pt` |
| `inputs/spikepush600/` | the slow net's deploy.yaml (vx -0.5..7.0). The exported network (md5 2fa46a89, debug info stripped) is `policy/nets/slow_calm.pt` |
| `../slow_net/05_pushes_1p6_exported_slow_calm/` | its training checkpoint, params, exact code and README (recipe, pick, retrain, export) |
| `../slow_net/04_spike_thigh_clearance/` | its parent (the slow net of router v1 / v2), same layout |
| `../slow_net/03_wheels_heading_sprint_chain/` | spike600's parent, the end of the chain from legs-only v6w5, same layout |
| `../slow_net/rebuild_tree.sh` | rebuilds any model's exact training tree from the repo root + its `code_overrides/` and checks it against `TREE.sha256` |

The repo root's `scripts/chain/chain_stage.sh` holds the recipe of every stage of the chain. Further back: legs-only
v6w5 and its donor in [`legs_only/`](../slow_net/LEGS_ONLY_STAGES.md); Stride v3's training in
[`stride_v3/`](../stride_v3/README.md).

## Tried and not used
| what | why not |
|---|---|
| switch at 0.45 / 0.65 (router v1), smoothstep blend 0.3 / 0.8 ("router A") | more falls: v1 47 / 47, router A 48 / 53 vs v3 25 / 26 (L0a-L3, s42 / s43) |
| switch at 4.0 / 4.5 or 5.0 / 5.5 | better on L0a-L3, but the slow net falls under 300 N shoves at 3-6 m/s (L4mid veto) |
| spikepush checkpoints 200 / 800 | more falls than 600 |
| command slew 4 m/s² (`stride_retry.py --slew 4`) | fixes the 6.2 -> 8.5 step locally, no arena gain |
| slow net trained at 2.5 ms physics, with or without 8.5 m/s sprints (stages `spike_dt25*`) | more falls; self-collisions 46 -> 115 |
| knee-fold margin (`iterations/knee_margin.py`, stage `knee_a`), high-speed expert (stage `speed_a`) | tried on the it21b line; not part of the final chain |

## Notes for future training
- mjlab trains with implicitfast at 5 ms; the scoring sim is RK4 at 5 ms. implicitfast at 5 ms under-reproduces sprints
  (it21b plain dash cmd 7: RK4 6.63 vs implicitfast 5.84 m/s best 2 s). `XT_SIM_DT=0.0025` (`iterations/sim_dt.py`)
  trains at 2.5 ms / decimation 8 with the actuator delay rescaled, but the 5 ms clearance tuning does not carry over.
- The it17 / it20 sprint commands were drawn on [6, max(curriculum cap, 6)], and the tracking curriculum cap hovers at
  5.5-6.75, so raising the ceiling never reached the commands. `XT17_SPRINT_HI` sets the sprint top directly.
