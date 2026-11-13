# stride_handoff: PR #17 plus a hardened PR #12 champion for plain 1-7 m/s, the standing launch and stops

Deploy-side only: no network in this folder was trained for it. The shipped `submission/final.pt` wraps two existing
policies, both run every tick:

| input | what it is | where it comes from |
|---|---|---|
| `inputs/pr17_f2v3/` | PR #17's `submission/final.pt` (F2 router v3: Stride v3 + spikepush600, sprint retry on), byte-identical, with its `deploy.yaml` / `agent.yaml` | PR #17 head `156a29b` |
| `inputs/champion_pr12/` | PR #12's `submission/final.pt` + `final_weights.pt` (it21_b model 1600); the run folder with `params/` is `iterations/it20_cheetah/runs/2026-11-06_05-04-41_it21_b/` | PR #12 head `e9953e5` |

```
champion_pr12 --euler_heading.py (--tau_i 4 --lp_tau 1)--> --deploy_wrap.py (--calib champion --ramp 3)--> champion
pr17_f2v3 + champion --handoff.py (--all --mid_only --ramp 3 --launch_s 1.0)--> final  (debug_pkl stripped -> submission/final.pt)
```

## Rebuild
```
bash stride_handoff/build/build.sh --check     # max action difference vs submission/final.pt must be 0.0
```

## The three hardening steps on the champion (PR #12 m1600, deploy limit 7 m/s)
- **Euler heading feed** (`iterations/it26_allin/euler_heading.py --lp_tau 1`): the trained heading integrator gets
  the body z-rate plus a 1 s low-passed difference to the Euler heading rate. At the flying trot the roll-pitch
  oscillation turns the robot with near-zero mean body z-rate, so the integrator never saw payload drift. Drift on the
  payload heading test goes from +11.2 / -8.2 deg to +3.4 / -2.8 deg. Level-robot output is unchanged (checked in the script).
- **Stick calibration** (`deploy_wrap.py --calib champion`): an inverse map of the champion's measured command
  response below 3 m/s, identity from 3 m/s up, so full stick is untouched.
- **Deceleration ramp** (`iterations/it24_brake/ramp.py`, 3 m/s^2): a dropped stick never steps the command to 0. Calf
  peaks after a release from 7 m/s fall from up to 2.1x to 1.08-1.17x no-load.

## The hand-off rules (`build/handoff.py`)
- **Above 7 m/s PR #17 drives, unchanged** (`--mid_only`): Stride's sprint, its classifiers, guard and recovery route.
  Handing rough ground above 7 m/s to the champion instead (`--latch`, `--guard_yield`) was tried and rejected: the
  champion at 5-7 m/s grazes itself on 9-15 cm rocks and under 450 N pushes where Stride's 3-4 m/s crawl survives
  (three-seed ladder 69-71 / 93 against PR #17's 76).
- **Plain forward requests in (1, 7] m/s go to the champion** (`--all`; |vy| < 0.1 and no pose command). PR #17 keeps
  reverse, sideways, turn-in-place, pose requests and everything at 1 m/s and below.
- **Standing launch** (`--launch_s 1.0`): for the first 1.0 s after a > 7 m/s request leaves standstill, the champion
  launches, then Stride takes over. PR #17 hands Stride every 8.5 m/s request from the first tick, and Stride's
  standing launch is behind both of PR #17's gate failures (rockfield slalom + push with 5 kg self-collides at 0.71 s;
  grass dash with 5 kg tips over at 19-21 s). Costs 0.12 s on the flat 100 m at 0 kg. A 1.5 s launch was worse.
- **Crossfade** 0.2 s between the two outputs; the champion is fed min(cmd, 7).
- **Ramp** 3 m/s^2 on the whole output, so stops from 8.5 m/s no longer spike the calf to 2.0x no-load.

## Evaluation
`eval/run_arena.sh` runs PR #17's own arena (`arena/levels`, scorer `arena/scripts/arena_score.py`); `eval/run_gate.sh`
runs our stability gate (51 cases, at 8.5 and at 7 m/s), the 31-case margin ladder and the 8.5 m/s holdout / brake /
drift suites (`eval/suites`, scenes force-added under `xterra_loco/mjlab/assets/dhav1w/xmls/`). Compare with
`eval/gate_report.py` and `eval/ladder_report.py`. Results are in `submission/MODEL_CARD.md`.

`scripts/sim2sim_mujoco_dhav1w.py` and its `_actuator` / `_analytics` / `_scene_*` helpers are updated here: PR #17
ships `main`'s older driver, which rejects the arguments its own backtester passes (`--actuator-scale`,
`--overspeed-torque`, ...), so every arena case fails with "sim2sim exited with status 2" on a fresh clone of PR #17.
