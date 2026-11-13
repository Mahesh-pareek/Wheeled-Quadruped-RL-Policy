# router_v2: everything needed to rebuild and retrain `submission/final.pt`

| path | what |
|---|---|
| `build/lowspeed_router.py` | builds the router .pt from a slow and a fast policy dir (`--switch lo,hi --fade_s` = F2 hard switch, used with `--switch 2.0,2.5`; without it, the older smoothstep blend "router A") |
| `build/stride_retry.py` | Stride v3 wrapper: `--step_warmup` (used, 75), `--retry_s` (used, 1.5: clears a confidence hold that lasted 1.5 s with the guard quiet; the arena showed one extra rubble self-collision run with it on, but without it the robot stays at ~4.6 m/s after a fast turn until the command drops below 7), `--slew` (command slew, experimental) |
| `build/input_clip.py` | outermost wrapper of `final.pt`: clips NaN / inf / out-of-range inputs to the limits in `deploy.yaml` (commands, pose commands, observation clip); identical actions inside them |
| `build/selfcheck.py`, `build/trace.py` | check a wrapper/router against its inputs on recorded backtester traces |
| `inputs/spikepush600/` | slow net of v3 as exported (`policy.pt` md5 2fa46a89, debug info stripped, deploy limit vx 7.0) + its card |
| `inputs/spike600/` | its parent, the slow net of v1 / v2 (`policy.pt` md5 428f9f0f, debug info stripped) + its card |
| `inputs/stride_v3/` | fast net, byte-identical to PR #14 `submission/final.pt` (md5 913ed761), with its MODEL_CARD |
| `training/spikepush600/` | the spikepush600 training checkpoint (`model_600.pt`), its params, and the code that trained it (`code/`, `CODE.md`) |
| `training/spike600/` | the spike600 training checkpoint (`model_600.pt`), its params, and the code that trained it (`code/`, `CODE.md`) |
| `training/it21b/` | spike600's parent it21b (`model_1600.pt`, md5 43abfae9, chain r3 from v6w5), its params, and the code of chain r3 (`code/`, `CODE.md`) |
| `CARD_router.md` | candidate card from the arena |

The scripts at the repo root are the latest versions (they rebuild every stage with the recipes in `chain_stage.sh`).
The code each model was actually trained with is kept with it: `training/<model>/code/` (see `training/<model>/CODE.md`).

## Retrain spike600 (from repo root, mjlab venv)
```
cp router_v2/training/it21b/model_1600.pt logs/warm/it21b_r3_model_1600.pt
CHAIN_TAG=spike HARD=1 bash scripts/chain/chain_stage.sh spike_a logs/warm/it21b_r3_model_1600.pt 4096 cuda:0
# export exactly like inputs/spike600:
python iterations/it10_heading/make_submission.py <run>/model_600.pt <run>/params spike_600 --add_gI 12 --vx 7.0 --out_root pkgs
```
Stage recipe (`spike_a` in `scripts/chain/chain_stage.sh`): it21_b's recipe (it20_cheetah task, 7.0 ceiling, hard
conditions: motors 0.85-1.0, low grip 0.25, side-wheel collision terms, heavy payloads, 1.5 cm self-clearance) + `XTC_SPIKE=1`,
anchored to the parent (1.0 -> 0.2 over 300 it), LR 1e-4, 600 it, 4096 envs (~25 min on one GPU).
Training card: `training/spike600/TRAINING_CARD.md`.

## Retrain spikepush600 (the v3 slow net)
```
cp router_v2/training/spike600/model_600.pt logs/warm/spike600_model_600.pt
CHAIN_TAG=spike_push HARD=1 bash scripts/chain/chain_stage.sh spike_push logs/warm/spike600_model_600.pt 4096 cuda:0
python iterations/it10_heading/make_submission.py <run>/model_600.pt <run>/params spikepush600 --add_gI 12 --vx 7.0 --out_root pkgs
```
Stage `spike_push`: spike600's recipe + `XT_PUSH_XY=1.6` (training pushes ±1.1 -> ±1.6 m/s), 600 it (~25 min).
The shipped run was trained 0-400 and then resumed to 800. Training card: `training/spikepush600/TRAINING_CARD.md`.

it21b's own lineage (v6w5 -> it10_sfw -> it11_b -> it16_c -> it17_a -> it18_f -> it21_b) uses the same
`chain_stage.sh` stages; the stage-0 code and the v6w5 start checkpoint are in `legs_only/` (README there).
Stride v3's training code is in `stride_v3_training/` (an overlay on `main`); its stage checkpoints are in PR #14.

## Notes for future training (found while building this)
- mjlab trains with implicitfast at 5 ms; the scoring sim is RK4 at 5 ms. implicitfast at 5 ms under-reproduces sprints
  (it21b plain dash cmd 7: RK4 6.63 vs implicitfast 5.84 best 2 s). `XT_SIM_DT=0.0025` (`iterations/sim_dt.py`) trains
  at 2.5 ms / decimation 8 with the actuator delay rescaled. A2 retrained at 2.5 ms did NOT beat spike600 (more falls).
- The it17/it20 sprint commands were drawn on [6, max(curriculum cap, 6)] and the tracking curriculum cap hovers
  5.5-6.75, so raising the ceiling never reached the commands. `XT17_SPRINT_HI` (`iterations/it17_fastcap/commands.py`)
  sets the sprint top directly. Tried with 2.5 ms physics (spike recipe + `XT17_SPRINT_HI=8.5`, 1200 it): top speed only
  ~6.3-6.75 m/s, better under mid-speed shoves, but self-collisions 46 -> 115 in the arena (the 5 ms clearance tuning does
  not carry over to 2.5 ms). Not used.
