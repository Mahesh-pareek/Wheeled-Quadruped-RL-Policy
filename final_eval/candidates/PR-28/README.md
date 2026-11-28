# PR #28 — Stability alternative

**Pinned source commit:** `ce57ef09833138d0d3e7a1aa7b2d8925baeb2b78`

## Contents

- [Source pin](source/README.md)
- [Reconstruction procedure](source/RECONSTRUCTION_PROCEDURE.md)
- [Exact final architecture](architecture/FINAL_ARCHITECTURE.md)

## Scope

Adds an optional Stride stability policy under `policy/alternatives/stride_stability_v1/`. The existing default submission and shared policy files remain unchanged. The alternative combines controlled and fast actions, retains the stop-trained specialist, and adds a short acceleration forecast after high-speed operation has been requested.

## Reconstruction procedure

Default unchanged (only docs and `policy/alternatives/` changed since `894a4f8`); both the default and the alternative rebuild with action difference 0 on 29 Nov. Procedure in [source/RECONSTRUCTION_PROCEDURE.md](source/RECONSTRUCTION_PROCEDURE.md).

## Exact final architecture

Default tree + StopSelector in the nominal slot, 75 / 25 SpeedBlend in the robust slot, a confidence-recovery release, and a latched 25 ms acceleration forecast in the outer clamp. Details in [architecture/FINAL_ARCHITECTURE.md](architecture/FINAL_ARCHITECTURE.md).
