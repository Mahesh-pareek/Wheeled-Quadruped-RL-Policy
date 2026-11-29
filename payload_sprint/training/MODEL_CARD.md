# payload10_v1 (29 Nov 2026)

Continues `riskfix_v1_0111_27nov`, run `rf2_s3`, checkpoint `model_3996.pt` (sha256 3bef83a4...79d3ca8c), the sprint actor shipped in PR #35 and grafted into H2.
Code is a copy of that iteration; the only change is the `STRIDE_PAYLOAD_MAX` knob in `iterations/stride_control/env_cfg.py` (default 5.0 = unchanged).

Arms (rf2_s3's exact knobs, `iterations/payload10/rf2_s3.env`, plus):
- `pl_p1`: payloads up to 10 kg (`STRIDE_PAYLOAD_MAX=10`).
- `pl_p2`: p1 + stronger same-trunk clearance penalty (`XTC_W_ST=-1`, was -0.5).

Launcher: `iterations/payload10/hpc/launch_pl.sh` (one debug-queue link per arm). Evaluation runs on the laptop (graft into H2, PR #22 back-tester).

## Rounds (debug-queue links, ~400 iterations each, read out on the laptop)

| Round | Checkpoint | 6 seeds x 2 sensing presets (252 cases) | 10 kg suite, seeds 42+7 | Flat 100 m, real (mean of 6 seeds) | Worst tilt |
|---|---|---|---|---|---|
| H2 (source m3996) | - | 251/252 | 14/18 (s42) | 16.53 s (s42) | 37.1 deg |
| 1 | pl_p1 m4300 | 252/252 | 35/36 | 16.61 s | 48.0 deg (marble, hard, s3) |
| 2 | pl_p1 m4699 | 83/84 (s42+7) | 34/36 | 15.89 s (s42) | - |
| **3** | **pl_p1 m5098** | **252/252** | 34/36 | 17.09 s | **31.8 deg** |
| 2 | pl_p2 m4699 | 83/84 (s42+7) | 34/36 | 17.58 s (s42) | - |

Evaluator: PR #22 back-tester, organisers' physics, bench leg curve, hardware sensor noise, Mahony attitude;
real = 5 ms action delay, kp 0.5; hard = 10 ms action + 5 ms obs delay, kp 1.0. Seeds 42/7/1/2/3/4.
Reference P5 (PR #28 stability alternative): 252/252, 10 kg 36/36, 19.50 s.

## submission/ (stored 29 Nov at the user's request; round 3 chosen for tilt margin)

- `final.pt`: the composed controller H2p1r3 = PR #28-alt StrideV3 tree with PR #35's sprint replaced by pl_p1 m5098
  (actor mlp.* -> expert.core.core.*; the other 13 networks unchanged), StrideV3 overrides threshold 0,
  recovery_confidence_threshold 0, sprint_rise 0.02. sha256 f8238a56...87f4a1. Same file that was evaluated.
- `deploy.yaml`: PR #28-alt's (360 inputs, 16 actions, 50 Hz). sha256 f230fa8f...e6dbe894.
- `final_weights.pt`: `logs/him_rsl_rl/mjlab/stride_control/2026-11-29_13-33-19_pl_p1/model_5098.pt` (sha256 a6b34cb1...9bc6).
- `agent.yaml`: that run's `params/agent.yaml`.
Built on the laptop with scratchpad hyb/build_var.py; not yet timed on a Raspberry Pi.
