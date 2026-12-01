# Frozen actor inputs

These are inherited TorchScript actors, estimators and confidence networks used by `tree.py`. They were not retrained by this parameter search. `slow_calm_assist.pt` is the additional frozen standing assist. Debug metadata is omitted; reconstruction/output parity is checked.

## MISC

The caller shares duplicate actor weights while keeping separate routing/heading state, following the parent architecture.
