# Build the stability alternative

## 01 — Follow the flow

`actors/` + `policy/nets/` (three from `v2_nets/`) → `tree.py` → switching blocks → predictive motor clamp → TorchScript.

## 02 — Files

| File/folder | Purpose |
|---|---|
| `build.py` | Checks dependencies, builds into a separate directory and verifies 3,072 stateful actions |
| `tree.py` | Assembles the alternative using the candidate-specific routing settings |
| `blocks.py` | Frozen routing blocks, including the experimental confidence-recovery release |
| `stop_selector.py` | Blends moving and stopping actors below 0.5 m/s command |
| `speed_blend.py` | Combines controlled and earlier fast actions at 75% / 25% |
| `latched_acceleration_clamp.py` | Predicts motor demand once high-speed running has been requested |
| `clamp_consts.json` | Frozen joint gains, scales, motor curve and observation offsets |
| `actors/` | The two new actor exports; all other networks are reused unchanged |
| `v2_nets/` | The speed bands v2 versions of `gallop.pt`, `slow_calm.pt` and `stride_sprint.pt`, which this branch's `policy/nets/` replaced; the build reads them from here |
| `provenance.json` | Exact model, actor, shared-network and checkpoint hashes |

## 03 — Rebuild

From the repository root:

```bash
python -I policy/stride_stability_v1/02_source/build.py /tmp/stride-stability-build
```

The output is a fresh `final.pt`, `deploy.yaml` and `rebuild_check.json`. Archive bytes may differ across serialization environments; the action check must remain exactly zero. This verifies reconstruction, not physical safety.

## 04 — Notes

The default's `policy/blocks.py`, `policy/tree.py`, `policy/build.py` and networks are not modified. The frozen candidate blocks are intentionally separate so the default routing remains intact. Shared-network hashes are pinned to the evaluated speed bands v2 networks (the three that differ on this branch are in `v2_nets/`).
