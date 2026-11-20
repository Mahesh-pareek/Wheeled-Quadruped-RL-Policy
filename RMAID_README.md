# PR #14 + RMA / Intrinsic Dynamics Head

This is PR #14's code (Stride Control v3) plus `iterations/stride_rmaid/` and
`scripts/stride_rmaid/`, which replay PR #14's whole training chain in four
variants: K (PR #14 re-run, the control), RMA, IDH, BOTH.

* What and why: `iterations/stride_rmaid/README.md`
* Running on the cluster: `RUN_ON_CLUSTER.md`
* Checks: `PYTHONPATH=.:scripts/stride_control python -m pytest iterations/stride_rmaid/tests -q`
  and `python scripts/stride_rmaid/check_parity.py` (rebuilds PR #14's policy exactly)
