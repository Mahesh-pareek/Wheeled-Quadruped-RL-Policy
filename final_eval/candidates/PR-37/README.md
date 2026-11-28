# PR #37 — Speed bands v3

**Pinned source commit:** `356637514e94790015a3a62035e2a8f6f827a6cb`

## Contents

- [Source pin](source/README.md)
- [Reconstruction procedure](source/RECONSTRUCTION_PROCEDURE.md)
- [Exact final architecture](architecture/FINAL_ARCHITECTURE.md)

## Scope

Replaces the gallop, slow, and sprint networks in the speed-band policy with sideways-trained variants. The slow band extends to 2.5 m/s; the gallop covers 2.5–6.5 m/s; and Stride blends into the sprint network from 7.0–7.5 m/s. The sprint gate and recovery are off. Hip side joints are clamped at export; the torque clamp is off by default and can be enabled in the policy tree.

## Reconstruction procedure

Rebuild verified on 29 Nov (action difference 0 over 3,072 stateful steps); every gallop, slow, shove and sprint stage with its checkpoint hash and export command in [source/RECONSTRUCTION_PROCEDURE.md](source/RECONSTRUCTION_PROCEDURE.md).

## Exact final architecture

SpeedBands(gallop 2.5–6.5) > BrakeRamp > InputClip > SlowOrStride(2.5 / 3.0) > {SlowNet(slow_calm, hh400), StrideRetry > StrideV3(gallop in the nominal slot, sprint 7.0 → 7.5, gate and recovery off)}; hip clamp baked into three nets, torque clamp off. Details in [architecture/FINAL_ARCHITECTURE.md](architecture/FINAL_ARCHITECTURE.md).
