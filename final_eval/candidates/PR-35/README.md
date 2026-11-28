# PR #35 — OmniSwitch

**Pinned source commit:** `f9b2a879806bbd3271c82960a3168546e529f768`

## Contents

- [Source pin](source/README.md)
- [Reconstruction procedure](source/RECONSTRUCTION_PROCEDURE.md)
- [Exact final architecture](architecture/FINAL_ARCHITECTURE.md)

## Scope

Adds a standing-command switch that routes low-speed lateral or yaw commands to a trained omni-directional network with a 0.2 second crossfade. A stick calibration compensates for measured dead zones while standing and fades to identity by 0.5 m/s. Other commands retain the prior policy output.

## Reconstruction procedure

Rebuild of `final.pt` from the shipped networks verified on 29 Nov (action difference 0 over 3,072 stateful steps), with the switch off equal to PR #31 (difference 0); full training lineage of every network in [source/RECONSTRUCTION_PROCEDURE.md](source/RECONSTRUCTION_PROCEDURE.md).

## Exact final architecture

CommandRamp > InputClip > StandCalib > SlowOrStride > {OmniSwitch(spikepush600, it23 c), StrideRetry > StrideV3(rf4_b6 nominal, rf2_s3 sprint, Stride v3 nets)}; 13 networks, no clamp. Details, hashes and checks in [architecture/FINAL_ARCHITECTURE.md](architecture/FINAL_ARCHITECTURE.md).
