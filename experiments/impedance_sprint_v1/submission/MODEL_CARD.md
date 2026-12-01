# Sprint impedance v1 — experimental speed/recovery tradeoff

## Status and measured speed

Separate optional test policy; not a recommended replacement for PR44 or a hardware-ready controller. The root submission remains unchanged. All four independent normal-grip dash cases had a higher body-forward mean speed; effort and some roll/drift measures worsened. The original motor-first acceptance criteria were not met.

The highest independent **10-second-case mean after 2 seconds** was **7.031 m/s**, at an 8.5 m/s forward command. The development-case value was 7.263 m/s (parent 7.122); that was used during selection and is not independent validation. These means are not comparable to previously reported fastest 2-second windows around 8.8 m/s. No new maximum-speed certification or 100 m race result is claimed.

## Changes from PR44

1. Keep the parent at commit `54356595c6bbf08081c4f91aecd64bb7f581a61a`: its frozen PPO actors, routing, heading/sensing logic, stair guard, physical interface and inherited motor limiter.
2. Add the earlier standing calm-actor assist after 1.5 seconds of quiet zero-command rest, weighted by measured roll rate. This accounts for the standing push improvements; sprint impedance is disabled during these pushes.
3. Add six fitted sprint-impedance parameters. Joint error and joint velocity give small virtual stiffness/damping corrections, identical across legs for each joint type. Corrections are capped at 0.03 rad, restricted to straight neutral-pose unguarded sprinting, and shortened by descriptor target bounds. Wheel outputs receive no direct correction.

This is parameter-space policy search around frozen actors, not a new six-actor PPO ensemble. No critic or simulator-only quantity is used at inference. The public input stays 360 term-major history values; output stays 16 actions. Physical gains remain Kp=40/Kd=1 for legs; the extra target implements a virtual gain adjustment before the same delayed PD/motor pipeline.

## Fitting

Four antithetic directions (eight candidates) plus one finite-difference proposal; six bounded parameters; radius 0.5; direction seed 19. Matched 10-second 8.5 m/s-command cases at development noise seed 12042, no payload and offset 5 kg (+0.07,+0.07,+0.10 m). Frozen actors and all source are included. The selected calculated proposal was evaluated without further fitting. The six-parameter search config is the shipped `agent.yaml`; it intentionally is not a stock PPO runner config.

## Independent results against pinned PR44

Two independent seeds for the nominal dashes; additional stopping, turning, push, low-grip and rolling cases. All 11 pairs completed with no detected self-contact, nonfinite state or fall over 70 degrees in either policy. This is a limited simulated suite, not proof of safety.

| Case / seed | Mean vx, baseline → candidate (m/s) | Peak roll (deg) | Lateral RMS (m/s) | Motor effort change |
|---|---:|---:|---:|---:|
| dash_0kg / 71007 | 6.933 → 7.031 | 12.20 → 13.41 | 0.414 → 0.409 | +2.52% |
| dash_5kg / 71007 | 5.642 → 5.667 | 10.54 → 10.76 | 0.281 → 0.278 | +1.35% |
| dash_0kg / 109007 | 6.857 → 6.973 | 15.22 → 18.36 | 0.380 → 0.432 | +1.06% |
| dash_5kg / 109007 | 5.550 → 5.678 | 9.96 → 10.73 | 0.238 → 0.290 | +4.02% |
| stop / 71007 | 5.210 → 5.241 | 11.81 → 13.38 | 0.222 → 0.209 | +2.15% |
| turn / 71007 | 6.007 → 6.101 | 16.70 → 18.88 | 0.612 → 0.530 | +1.62% |
| push_0kg / 71007 | 0.044 → 0.039 | 29.74 → 28.01 | 0.488 → 0.498 | +2.31% |
| push_10kg / 71007 | 0.017 → 0.012 | 20.47 → 18.62 | 0.257 → 0.267 | -15.08% |
| lowgrip_0kg / 71007 | 5.931 → 6.967 | 14.73 → 13.90 | 0.163 → 0.385 | +14.36% |
| lowgrip_5kg / 71007 | 6.499 → 6.628 | 11.18 → 11.53 | 0.321 → 0.316 | +2.39% |
| rolling_3mps / 71007 | 2.764 → 2.764 | 1.24 → 1.24 | 0.011 → 0.011 | +0.00% |

Motor effort means the full-run average of squared applied leg torque, divided by the knee reduction where applicable and normalized by 38.71 Nm. It is a motor-side effort proxy, not measured current, electrical power, energy per metre or temperature. The speed/roll/lateral numbers have different aggregation definitions as shown in the evaluator; gains must not be combined into a claim of overall dominance.

## Limitations and regressions

- Normal-grip dash motor effort increases by 1.06–4.02%. This does **not** fix motor saturation or excessive torque requests. The new correction is outside the inherited limiter, so it can reintroduce requests above its window; the physical simulator clips them afterward. Do not interpret a clean applied-torque plot as feasible requested torque.
- Normal-grip dash peak roll worsens by up to 3.14 degrees. Candidate roll reaches 18.36 degrees in an unloaded dash and 18.88 degrees in turning. This fails a 17-degree roll requirement in those cases, despite no 70-degree falls.
- Low-grip unloaded speed improves from 5.93 to 6.97 m/s but lateral RMS rises from 0.163 to 0.385 m/s, and motor effort rises 14.36%. This is a substantial regression.
- Stopping/turning means include time before and after the command change; a higher mean is not automatically better braking or tracking. Inspect the full result rows, including request excess and joint-stop violations.
- Some inherited joint-stop and torque-request violations remain. No slopes, stairs, reverse/high-speed reversal, full yaw sweep or organiser scoring run was evaluated in this new suite.
- Motoring uses the measured P50 law. Braking is an assumed plateau, and the wheel curve remains a placeholder. No electrical/thermal model or real-robot validation is available.

## Reproduction

Read `../README.md`; `02_training/export.py` builds the architecture from the committed frozen actor files and strictly loads the raw tensor checkpoint. `03_evaluation/evaluate.py` runs the paired independent cases using the committed runtime/scene, 0.5 ms RK4/Newton physics, Mahony sensing, sensor noise and 5 ms action delay. The deployment contract is copied unchanged from the selected run. Zero-parameter parity and 1024-input original/sanitized/reconstructed export checks are recorded separately.

## MISC

PR44 original baseline SHA256: `5601eb4fb21a3607126fcb35657afc00fbe1b4de50e20d5b917111b4c233b870`.

Original selected export SHA256: `c5a614afad5ad6153722879e7fe10ff64f278abea6e639f2998a2e5999e34dad`. Packaged archives omit identifying debug metadata; output equivalence is verified, so binary hashes differ.

Selected parameters, stiffness hip/thigh/knee then damping hip/thigh/knee:

```json
[0.09277671788059509, 0.19571499303898074, -0.18855911557534644, 0.25216374365376365, 0.09785345371063252, -0.30719982102195215]
```

Submission SHA256 values:

- `final.pt`: `1b8274822baa4e93237e55e4345a71949bd9480fdf3bf63035fed4f82b4d7655`
- `final_weights.pt`: `d4e05798ac52fc01476f3d36661a4fae16bd4be541fdffffdf71ece80f16e261`
- `deploy.yaml`: `f230fa8fa4c1ccf98a14efca31ac3cb682fdfbd1e680569513e2ac5be6dbe894`
- `agent.yaml`: `91a36d8477e6a08c4b23c709faeaaeadb4bd3aa9924cd42e81e1dc5fc039c071`
