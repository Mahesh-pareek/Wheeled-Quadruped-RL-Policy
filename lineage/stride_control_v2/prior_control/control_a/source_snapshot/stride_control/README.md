# Stride control v1

An experimental continuation of the flying-trot policy. No new checkpoint has been promoted to `submission/`.

The first comparison covers eight exported policies and eleven cases per policy on the same official robot XML and MuJoCo 3.10.0. The XML SHA-256 is recorded in `benchmarks/baseline_protocol.json`; all case results are in `benchmarks/baseline_triage.csv`. These are initial screening runs, not an official competition score or evidence of hardware readiness.

| Policy | 100 m at command 6.5 | Fastest 1 s mean | Terminal drift | Turning score, −0.5 / +0.5 |
| --- | ---: | ---: | ---: | ---: |
| it11 reference | 17.45 s | 6.45 m/s | −1.02 m | 0.989 / 0.979 |
| it18f reference | 16.30 s | 6.87 m/s | +0.21 m | 0.992 / 1.000 |
| v3 reference | DNF: left diagnostic lane | 6.03 m/s before exit | +20.02 m | 0.577 / 0.496 |
| v3 with restored heading and gain 12 | 17.17 s | 6.59 m/s | −0.67 m | 0.992 / 0.982 |

The 6.5 m/s command exceeds v3's declared 5.5 m/s envelope and it11's 6.0 m/s envelope. At 5.5, v3 finishes in 17.28 s with a fastest one-second mean of 6.40 m/s. The peak columns above are measured motion, not commanded speed. Launch conditions differ from earlier reports; compare only runs within this protocol. No falls occurred in these 88 cases, but offset-payload lane control and turning in place remain weak. A 20 m half-width diagnostic lane does not certify compliance with the normal 5 m lane.

## Implementation

`policy.py` restores the twelve heading-history columns that were removed from v3's actor, using its own ancestral checkpoint. It preserves every existing actor parameter and exactly preserves its first-layer output when the added inputs are zero. This is architecture restoration, not averaging independently trained networks. The gain initialization and reflection approach follow the control mechanism evaluated in it11. The resulting heading filter accepts the existing 360-input interface, maintains state at 50 Hz, and requires episode reset handling.

`observations.py` shares one gyro sample between the actor and heading filter, updates each environment once per control step, and resets only the affected environments. Local tests compare its chronological feature values against the exported module.

`env_cfg.py` uses 50% held sprints from standing starts, 25% mixed velocity commands, 5% slow driving, 5% lateral driving, 5% turning in place, and 10% standing. Payload inertia changes at resets, with an independent nominal-payload draw for every reset. Wheel contacts include rolling resistance; joint effort and velocity limits come from the existing DC motor model. Self-contact and excessive tilt terminate training episodes. The trainer uses 5 ms implicit integration for throughput; evaluation uses the official XML's 0.5 ms RK4 integration. This remaining numerical difference must be judged by independent evaluation.

`regularizer.py` adds a frozen warm-start teacher penalty and reflection-consistency loss through the installed PPO auxiliary-loss interface. Small fixed learning rates, low exploration, frequent saved checkpoints, and subsequent simulation comparisons are intended to reduce destructive fine-tuning. They do not guarantee improvement.

## Running

Use `scripts/stride_control/train.py` with task `xTerra-StrideControl-Dhav1w-v1` and an explicit 372-input actor / 416-input critic checkpoint. Run the short `train.pbs` integration check before `stage.pbs`. The stage script trains, exports all saved checkpoints, and benchmarks them. Use a unique stage name and output directory for every attempt; existing packages are preserved.

All cluster computation belongs in the approved main queue. Submit PBS files from the isolated iteration root so `DHAV_REPO`, runtime state, logs, checkpoints, and reference copies remain under that root. The main queue requires at least one GPU allocation, including for CPU-based evaluation. Do not run Python, training, evaluation, or packaging on a login node.

Promotion requires comparison against both original policies and stronger later references: 100 m time, measured speed, lane containment, loaded and asymmetric-payload control, turning and low-speed tracking, stop/restart behavior, perturbations, efficiency, and failure counts. A candidate that improves only one metric is retained as an experiment rather than presented as an overall winner.
