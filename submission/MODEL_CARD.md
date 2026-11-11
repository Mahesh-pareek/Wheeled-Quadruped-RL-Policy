# DHAV-Hy — world_plane200

Updated 2026-11-11. Selected for external evaluation after the completed terrain comparison.

**Passed 440/440 cases in the finite simulator safety matrix. This does not qualify the full speed, course-tracking or hardware requirement.**

## Selection and training

Among fully safety-passing policies, this model had the highest mean world-x progress speed after 5 s across the 220 command-7 cases: **5.383 m/s**. Selection uses forward progress rather than body speed alone, because a turning robot can have high body speed while making poor course progress.

The resumed `world_launch_plane400_resumed` run completed through checkpoint 399. It used 2,048 environments, 30 s episodes, 0–10 kg payload randomization, ±7 cm horizontal COM offsets, an infinite plane, and flat/sand/ice material randomization. The paused run was resumed from its last persisted checkpoint, model_0, with optimizer state restored. Mud was tested for generalization, not included in this training distribution. The earlier finite-floor run was superseded and not used as a new selected checkpoint.

The selected artifact is `world_plane200`; exact lineage and checkpoint hashes are in `provenance.json`. Checkpoints 50 and 100 passed 14/24 and 21/24 screening cases respectively and were rejected. Checkpoints 200 and 399 passed their 24-case screens and received the full matrix. The earlier fast submission passed only 290/440 cases and is superseded for terrain evaluation.

## Interface and files

`final.pt` is self-contained TorchScript; load with `torch.jit.load(..., map_location="cpu").eval()`. Input is float32 `(1, 360)`, output `(1, 16)`. Six observation frames are term-major, oldest first. The wrapper adds 12 heading values to the 372 → 512 → 256 → 128 → 16 ELU actor. Action order, scales, nominal joints, PD gains, torque-speed curves and limits retain the baseline deployment contract.

The policy is stateful and batch-size 1. Call exactly once per 50 Hz control step, in order; call `policy.reset()` at episode start and backfill observation history as specified in `deploy.yaml`. Use separate instances for independent robots. Public forward commands remain −0.5 to 7.0 m/s.

World-heading feedback uses a 20 s leaky integral, 0.5 s low-pass, speed gate 0.3–0.8 m/s and mirror averaging 0.5. `final_weights.pt` contains exactly matching raw actor tensors, with inherited/trained critic retained and optimizer omitted. Raw weights alone omit the wrapper. Re-export requires world yaw enabled, tau_i=20 and **zero additional heading gain**, because the gain is already in the weights. `agent.yaml` records the source runner configuration; `deploy.yaml` is the evaluation interface.

Descriptor timing: sim_dt=0.0005 s, decimation=40, policy_dt=0.02 s. Qualification used MuJoCo 3.10.0, PyTorch 2.10.0 and 0.0005 s physics steps (40 per policy step). If the selected baseline descriptor retains 0.005/4 training metadata, the evidence still applies only to the finer evaluation timestep.

## Qualification protocol

Every case ran for 60 s with forward command 5 or 7 m/s and zero lateral/yaw command. The four surfaces were reference flat ground, sand proxy, ice proxy and a compliant 3 cm mud layer over firm substrate. There were 296 nominal cases: unloaded at center, plus 2.5/5/7.5/10 kg at all nine combinations of x/y ∈ {−0.07, 0, +0.07} m. The 144 holdouts covered 5 kg centered and 10 kg centered/four corners with initial leg-joint noise ±0.02 rad and seeds 7/42/101. Payload COM height was fixed at +0.10 m.

Strict safety checks included the initial state and every physics step: zero self-contact, zero non-wheel robot/world contact, zero absolute roll/pitch ≥70°, finite states/actions and complete sampling. Contacts count physics steps, not separate incidents. The selected model passed every case. Peak absolute roll/pitch were 17.81°/11.95°.

## Nominal centered speeds

Means below are body-frame forward speed after the first 5 s at command 7 m/s; they are not whole-course averages.

| Payload (kg) | Terrain | Mean speed (m/s) |
|---:|---|---:|
| 0 | flat | 7.1637 |
| 0 | ice | 5.5534 |
| 0 | mud_layer3cm | 5.9119 |
| 0 | sand | 6.2548 |
| 5 | flat | 6.4887 |
| 5 | ice | 4.9135 |
| 5 | mud_layer3cm | 5.2491 |
| 5 | sand | 5.8038 |
| 10 | flat | 5.8169 |
| 10 | ice | 4.4624 |
| 10 | mud_layer3cm | 4.9026 |
| 10 | sand | 5.4576 |

## Remaining limitations

Across the 220 command-7 cases, 1 met the 7–7.5 m/s mean gate and 0 met every one-second window after 5 s. Worst observed lateral drift over the complete matrix was **108.48 m in 60 s**. Passing contact/fall checks therefore does not establish straight-course control or the full speed goal.

The surfaces are contact-material proxies, not calibrated grains, fluid mud, suction, permanent ruts or ice blades. Uneven ground, slopes, turning commands, broader disturbances, sensor/latency sweeps, payload-height variations, continuous offsets/masses and hardware remain unqualified. Historical 15 kg results belong to earlier models and do not certify this selected model. Finite simulations are not a no-fall/no-collision guarantee outside these cases.

## Evidence and integrity

`evidence/terrain_qualification.md` and `.json` compare all models, including failures. [Comparison figure](evidence/terrain_qualification.png) shows safety, loaded speed and drift. Each packaged study includes its complete manifest, result records and summary. Full per-case traces remain in the repository under the corresponding `results/` directories; they are omitted from this compact evaluation ZIP. `SHA256SUMS` covers every packaged file.

`final.pt` SHA-256: `b11ef97888b70e2faf825e1c497c80110c0cded45781feb3b04ae92e9921aacd`.
