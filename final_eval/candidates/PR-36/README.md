# PR #36 — Stride ensemble

**Pinned source commit:** `7decf5af4ee914c94cf8215576d7c19dbdd86cca`

## Contents

- [Source pin](source/README.md)
- [Reconstruction procedure](source/RECONSTRUCTION_PROCEDURE.md)
- [Exact final architecture](architecture/FINAL_ARCHITECTURE.md)

## Scope

Combines forward, lateral, and spin experts in one policy using a rule-based command router with hysteresis. All experts run each step so their internal filters and oscillators stay current; the selected expert fades in over 0.2 seconds. The lateral and spin experts use their own rear-leg default pose, with actions translated back to the shared pose.

## Reconstruction procedure

`verify_ensemble.py` passes all 9 checks on 29 Nov; exact training lines, checkpoint chains and hashes for all three experts in [source/RECONSTRUCTION_PROCEDURE.md](source/RECONSTRUCTION_PROCEDURE.md).

## Exact final architecture

Rule-based router with hysteresis on the newest command, 0.2 s fade, all three experts called every step, lateral / spin poses converted to the forward expert's. Details in [architecture/FINAL_ARCHITECTURE.md](architecture/FINAL_ARCHITECTURE.md).
