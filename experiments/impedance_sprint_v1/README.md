# Sprint impedance: an experimental tradeoff

This version adds a small sprint controller and standing push assist to the pinned PR44 policy. It is a separate test policy. The repository's default `submission/` is unchanged.

Independent flat tests found slightly higher mean speed in all four normal-grip dash cases. This costs more motor effort and sometimes more roll or drift. It is **not** a motor-load fix, a general stability improvement, or a hardware-ready policy.

## Read in this order

1. **01_policy** — the controller, inherited decision tree and frozen actor files.
2. **02_training** — the six fitted parameters, search algorithm and checkpoint exporter.
3. **03_evaluation** — independent results, comparison script and pinned simulation dependencies.
4. **submission** — the five files needed to load and reconstruct this optional policy.

The detailed gains and regressions are in `submission/MODEL_CARD.md`. Start there before using the weights.

## Quick use

From the repository root, with its dependencies installed:

```bash
python scripts/export_final.py --check experiments/impedance_sprint_v1/submission/final.pt
python experiments/impedance_sprint_v1/02_training/export.py --output /tmp/impedance_rebuilt.pt
python experiments/impedance_sprint_v1/03_evaluation/evaluate.py
```

The evaluation creates a new `03_evaluation/validation_results/` directory and refuses to overwrite one. Training writes to `02_training/search_results/`; it is not needed to use the shipped checkpoint. Read its README before spending compute.

## MISC

Parent: PR44 at `54356595c6bbf08081c4f91aecd64bb7f581a61a`. PR44 is unmerged; its frozen source and actors are explicitly included so this branch can start from main and still reconstruct the selected policy. This is an authorized derivative, not a claim that the inherited actors were newly trained here. Debug metadata was removed from packaged TorchScript archives; export verification records exact output parity. Numerical observations in the model card describe simulations only.
