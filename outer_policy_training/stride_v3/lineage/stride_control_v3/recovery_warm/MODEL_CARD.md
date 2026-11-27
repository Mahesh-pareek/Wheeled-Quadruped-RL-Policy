# Recovery warm-start note

The V2 terrain actor supplied the starting weights for the separate V3 recovery branch.

## 01 — Purpose

This records what was built and measured at the time.

## 02 — Where to go next

[Folder guide](README.md) explains the files and their role. Use PR #22’s
realism settings for new comparisons; historical results do not certify hardware.

# MISC

The original detailed record follows unchanged. Run IDs, hashes and commands
refer to the original release checkout. The lineage rename map connects old
stage paths to the current documentation tree.

Stride control v3 recovery training continues the preserved v2 terrain actor (terrain_training/model_100), extracted unchanged from its frozen weights bundle. This is a new recovery specialist; the high-speed actor, frozen v2 submission and the v2 release remain preserved. Training uses 4–14 cm half-buried sphere fields, rough heightfields, mixed ice/sand contact proxies, 0–5 kg rigid payloads at ±7 cm offsets, explicit strict self-contact termination, and a tile-boundary timeout so episodes cannot escape onto the flat border. The 40-update smoke validates the training/export/evaluation pipeline, not release safety. Final acceptance requires independent full closed-loop qualification.
