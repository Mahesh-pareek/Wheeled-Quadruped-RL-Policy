# outer_router: training code and checkpoints of the outer policy (the F2 router)

The outer policy in `submission/final.pt` comes from the F2 router: Stride v3 above 2.5 m/s, the spikepush600 slow net below 2.0 m/s. Its networks and switching now live in `policy/` (`policy/README.md`); this folder keeps their training history. The F2 router's own finished `final.pt` is not stored: the build below rebuilds it. This folder holds everything the F2 router changed or added, so that this branch carries every piece of code behind `final.pt`. It is a copy of the `f2-router/version-1_2026-11-13_12-42` branch: 882 files, that branch's 812 changed files plus the starter-code files its training trees refer to. One table cell in four copies of `iterations/it9_straight/README.md` was reworded, and the three `TREE.sha256` entries for it were updated to match.

Files that are byte-identical to another file of the repo are stored once: 410 of this folder's copies (most of its starter code, the repeated `code_overrides/` and Stride's per-stage source snapshots) are listed in the repo root's `COPIES.tsv` with their sha256 and the file they equal. `router_v2/training/rebuild_tree.sh` reads that list itself; for anything else that expects the full layout, put the copies back first with `bash scripts/restore_copies.sh outer_router/` from the repo root (`--clean` takes them out again).

It sits in its own folder because the F2 router and the gallop chain changed 31 of the same files (`iterations/hard_conditions.py`, `scripts/chain/chain_stage.sh`, the scene XMLs and others) in different ways. Putting both at the repo root would break one lineage or the other. **Treat this folder as the repo root for anything the F2 router's documents describe:** run its commands from inside `outer_router/`.

## What is where
- **`router_v2/`:** The F2 router build (`build/`), its two inputs' yamls and model card (`inputs/stride_v3`, `inputs/spikepush600`; the networks themselves are only in `policy/nets/`, see `router_v2/README.md`), and `training/{it21b,spike600,spikepush600}/`. Each training folder has the slow-net ancestor's checkpoint, its params, a README and its exact training code (`code_overrides/` on top of this folder, listed in `TREE.sha256`).
- **`legs_only/`:** the two legs-only models the slow net starts from (`models/v5lim`, `models/v6w5`), each with its checkpoint, params and the code that trained it.
- **`stride_v3_training/`:** Stride v3's training code, as an overlay on the starter code (`main`). Its README says how to lay it over a separate checkout of `main`. The stage checkpoints are on the `stride-control/version-3_2026-11-11_02-04-57` branch. Its benchmark suites (`iterations/stride_control/benchmarks/v3/surface_suite.json` and `terrain_suite.json`) use 7 generated scenes that the F2 router branch left out, because `.gitignore` skips `xmls/scene_*`. They are added here under `stride_v3_training/xterra_loco/mjlab/assets/dhav1w/xmls/`. They were regenerated with the branch's own generators: `scripts/stride_control/surface_suite.py --seed 42701` and `_scene_builder.resolve_scene`. Those generators are deterministic: they reproduce committed scenes such as `scene_surface_dirt_s22.xml` byte for byte. The overlay's own `backtester/` holds only 4 files, so copy `outer_router/backtester/` into the overlay as well (`cp -rn outer_router/backtester/. ../stride/backtester/`), or `surface_suite.py` fails on `backtester.terrain_catalog`.
- **`iterations/`, `scripts/`, `xterra_loco/`:** the root code the F2 router's training trees were built from.
- **`arena/`, `backtester/`, `docs/`:** The F2 router's arena levels L0a-L4mid, the scorer, and the evaluation package.

## Rebuilding a slow-net training tree
```bash
cd outer_router
bash router_v2/training/rebuild_tree.sh spikepush600 /tmp/tree_spikepush600
```
This rebuilds and checks the tree for each of `it21b`, `spike600` and `spikepush600`: 179, 180 and 181 files, all matching `TREE.sha256`.

## The new-XML slow net
`policy/training/spikepush600_newxml` is this lineage trained again with the same code and the same picks: v5lim `model_3999`, v6w5 `model_2999`, it21b `model_1600`, spike600 `model_600`, spikepush600 `model_600`. One thing changed. The two legs-only stages trained on this repo's current `dhav1w.xml` (wheel inertia 0.0007 / 0.0012 kg m²), where the F2 router's used the earlier one (0.0012 / 0.0022), as `legs_only/README.md` explains. Every stage from it10_sfw on already used the current model in the F2 router too. The final checkpoint and its run's params are in `policy/training/spikepush600_newxml/`. The shove net in `submission/final.pt`, hh400, is trained 400 more iterations from it (`policy/training/hh400/`).
