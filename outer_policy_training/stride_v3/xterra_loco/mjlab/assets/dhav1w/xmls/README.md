# Xmls

MuJoCo scene wrappers for low-friction, sand-proxy and changing-surface tests.

## 01 — Where this fits

[Parent folder](../README.md) → **xmls**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [scene_stride_ice_mu0.05_l256.xml](scene_stride_ice_mu0.05_l256.xml) | Low-friction ice-proxy scene; friction value is encoded in the filename. |
| [scene_stride_ice_mu0.10_l256.xml](scene_stride_ice_mu0.10_l256.xml) | Low-friction ice-proxy scene; friction value is encoded in the filename. |
| [scene_stride_ice_mu0.18_l256.xml](scene_stride_ice_mu0.18_l256.xml) | Low-friction ice-proxy scene; friction value is encoded in the filename. |
| [scene_stride_sand_long_s42701_l256.xml](scene_stride_sand_long_s42701_l256.xml) | Sand-contact proxy scene; this is not a deformable-ground material model. |
| [scene_transition_grass_wet_marble_s734.xml](scene_transition_grass_wet_marble_s734.xml) | Scene with grass, wet and marble contact regions for transition tests. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.

## Files restored from COPIES

These files belong here but are stored once elsewhere. The restore command in
the Stride entry guide recreates them at these paths with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `scene_stride_flat.xml` | [outer_policy_training/xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml](../../../../../../xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml) |
| `scene_surface_wet_marble_s739.xml` | [outer_policy_training/xterra_loco/mjlab/assets/dhav1w/xmls/scene_surface_wet_marble_s0.xml](../../../../../../xterra_loco/mjlab/assets/dhav1w/xmls/scene_surface_wet_marble_s0.xml) |
