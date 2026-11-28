# Exact final architecture: PR #36 (stride ensemble v1)

Verified 29 Nov from `tree/iterations/stride_ensemble/build.py`, `tree/submission/{deploy.yaml,ensemble.json}` and the
expert packages @ `7decf5a`. `verify_ensemble.py` passes all 9 checks (see `../source/RECONSTRUCTION_PROCEDURE.md`).

## Graph, in execution order (one call)

```text
final.pt   (TorchScript `Ensemble`, input float32 (1, 360), output 16 actions, one call per 20 ms)
1. backfill check: if every term's 6 frames are identical, or this is the first call → weights (1, 0, 0), mode forward
2. route on the newest command frame obs[0, 15:18] = (vx, vy, wz), with hysteresis → mode
3. first call only: weights = one-hot(mode), no fade
4. weights move towards one-hot(mode) by at most 0.1 per call (0.2 s fade), then renormalised
5. all three experts are called, every call, in this order:
   a0 = forward(obs re-expressed in its pose) − da[0]      experts/packages/forward_stride-cpg-v1/final.pt
   a1 = lateral(obs re-expressed in its pose) − da[1]      experts/packages/lateral_stride-locked-gate-v2/final.pt
   a2 = spin(obs re-expressed in its pose) − da[2]         experts/packages/spin_stride-locked-bench-v2/final.pt
6. output = w0·a0 + w1·a1 + w2·a2
```

No command ramp, no input clip, no torque clamp. 3 networks.

## Experts

| Slot | Expert | Run checkpoint | Package sha256 | Rear default (thigh / calf) |
|---|---|---|---|---|
| forward | stride-cpg v1 sprint (CPG + IK, 0–5 Hz) | `runs/stride-cpg_v1/2026-11-27_08-17-10_sprint/model_1999.pt` (`2487ef6c…`) | `9f2dbc9e79f04b75…` | 0.65 / −1.44 |
| lateral | stride-locked-gate_v2 | `runs/stride-locked-gate_v2/2026-11-27_03-54-41_lk_free/model_2950.pt` (`9e05a1cd…`) | `d2e1ae7474a65f5b…` | 0.87 / −1.37528 |
| spin | stride-locked-bench_v2 (measured motor curve, penalty above 90 % of it) | `runs/stride-locked-bench_v2/2026-11-27_04-47-58_bk_free/model_2850.pt` (`1a7b7096…`) | `14a0a2f9d45806d1…` | 0.87 / −1.37528 |

All three share observation terms, scales, clips, the 6-frame term-major history and the action scales; `build()`
refuses to build otherwise. Front default pose is 0.65 / −1.44 for all three.

## Router (`_route`, newest command frame)

| Mode | Enter | Leave (back to forward) |
|---|---|---|
| lateral | from forward: `|vx| < 1.0` and `|vy| ≥ 0.15` | `|vy| < 0.08` or `|vx| > 1.3` |
| spin | from forward: `|vx| < 1.0` and `|wz| ≥ 0.30` and `|vy| < 0.15` | `|wz| < 0.15` or `|vx| > 1.3` or `|vy| ≥ 0.15` |
| forward | otherwise, including standing still | – |

The leave rules run first, then the enter rules, in the same call. So spin → lateral (|vy| rises to ≥ 0.15 at low
vx) switches within one call, and lateral takes priority over spin when both enter rules hold.

Consequence (author's moving hand-off test, vy 0.5 held): sideways drops once vx passes 1.3 m/s (the forward expert
does not track vy) and resumes only below 1.0 m/s. The test was safe (clearance ≥ 28.5 mm, tilt ≤ 10°), but one knee
touched its stop at 3.8 rad/s.

## Blend and pose conversion

- Fade: `step = 0.02 / 0.2 = 0.1` per call; `w ← w + clamp(onehot − w, −0.1, 0.1)`, then `w / Σw`.
- The ensemble's default pose is the forward expert's (`defaults[0]`); the wheels have no offset.
- Per expert k:
  - `dq[k] = d_ens − d_k` (joint units) and `da[k] = dq[k] / action_scale` (action units).
  - Before the call, all six frames of `joint_pos_rel` (cols 54 + 16f … 70 + 16f) get `+ dq[k]`, and all six frames of
    `last_action` (cols 246 + 16f … 262 + 16f) get `+ da[k]`.
  - After the call, its action gets `− da[k]`.
  - The forward expert has `dq = 0`, so it sees the raw observation.
- The output is linear in the joint targets, so the mix is a mix of targets.

## State and reset

- Ensemble buffers: `weights` (3), `mode`, `started`.
- Each expert keeps its own state: the forward expert's CPG oscillators, and in all three a 20 s leaky heading integral
  plus a 0.5 s yaw-rate-error filter, fed in as 12 inputs over 6 frames (author's description for the lateral and spin
  experts). The heading error is gated by command speed (off below 0.3 m/s, fully on above 0.8 m/s).
- Calling every expert every step keeps that state current, so a hand-over needs no warm-up. In another tree, either
  call them every step or `reset()` them on hand-in.
- `reset()` resets all three experts and sets weights (1, 0, 0), mode forward, started false. A fully backfilled
  observation also resets the router (not the experts).

## Deployment contract (`submission/deploy.yaml`)

| Field | Value |
|---|---|
| policy_dt | 0.02 s, one chronological call every 0.02 s, batch 1 |
| declared sim_dt × decimation | 0.0025 × 8 (the training physics; the robot's 200 Hz PD loop does not change the policy rate) |
| observation | 6 frames × 60, `term_major_oldest_first`, 360 values |
| commands | vx −0.5…**9.5**, vy ±0.5, wz ±1.0 |
| default pose (thigh / calf) | front 0.65 / −1.44, **rear 0.65 / −1.44** (repo stance is rear 0.87 / −1.375) |
| `policy_state` | `command_routed_ensemble`, experts, router text, `fade_s 0.2` |

vx max 9.5 is the forward expert's training range, but any command ≥ 6 gives about 5.85 m/s. The author says vx max 6.0
would give the same top speed with much smaller full-stick tracking error (a contract-only change); mid-range commands
overshoot (4 → 4.68, 5 → 5.76).

## Artefact hashes (sha256)

| File | sha256 |
|---|---|
| `submission/final.pt` | `3ae5a826e433f993964d75714e583f9ae32b00c0e6cd33e0ea2724cb7a52cfd4` |
| `submission/final_weights.pt` | `dbcb24a387579cfa72b7b896057b63adcff0099c6e08c46970f2841f56034fd1` |
| `submission/deploy.yaml` | `2be5b16e876ad49a6fb328888ca265976eee1500477092a6a7f190378df771fc` |
| `submission/ensemble.json` | `f39ef14cee70859e2687e447a5023a2a191c886e08964685927c359b22f9363f` |
| forward / lateral / spin packages | `9f2dbc9e…d8`, `d2e1ae74…b6`, `14a0a2f9…1c` (full values in `ensemble.json`) |

## Build verification (29 Nov)

| Check | Result |
|---|---|
| `verify_ensemble.py` | 9 / 9 PASS (contracts, packages = fresh exports, `final.pt` = rebuild, `final_weights.pt` = checkpoints) |
| rebuild archive bytes | differ (`181be260…`); actions identical |
| laptop timing (author) | 2.3 ms per call, AMD Ryzen, torch 2.13 CPU, 1 or 8 threads. Not timed on a Raspberry Pi 4B |
| export | `torch.jit.trace` freezes the router's and reset logic's branches; `torch.onnx.export` failed. Needs a TorchScript runtime or a rewrite with explicit state |
