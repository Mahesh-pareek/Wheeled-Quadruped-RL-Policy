# Runnable stability policy

## 01 — Files

- `final.pt`: the exact HPC-tested TorchScript model. No Python source import is needed to load it.
- `deploy.yaml`: observation layout, joint order, gains, action scales and command ranges. It matches the default deployment contract exactly.

## 02 — Use

Explicitly pass both files to your evaluator. Input is float32 `(1, 360)`, output is 16 actions, at 50 Hz. Reset between episodes. This folder does not replace the repository's `submission/`.

## Notes

The tested model hash is in `../02_source/provenance.json`. See the parent guide for limitations and the source folder for rebuilding.
