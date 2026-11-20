#!/bin/bash
# The commands behind submission/final.pt (run from the repo root; CPU only, ~32 cores; each rollout is a backtester run).
# SCRATCH should be a fast local disk; OUT keeps logs, norm.npz and the W_*.npy / best_W.npy files.
set -eu
OUT=${OUT:-runs}; SCRATCH=${SCRATCH:-/tmp/sprint9}
export OMP_NUM_THREADS=1
# 1) ars1s: from W = 0
python sprint9/ars.py --out $OUT/ars1s --scratch $SCRATCH/ars1s --workers 32 \
  --iters 200 --dirs 14 --top 7 --nu 0.03 --lr 0.02 --duration 18 --t0 6 --center-seeds 4
# 2) ars8L: resumed from ars1s's best centre with more directions (shipped W = its best centre at test time)
python sprint9/ars.py --out $OUT/ars8L --scratch $SCRATCH/ars8L --workers 32 \
  --iters 1500 --dirs 28 --top 10 --nu 0.03 --lr 0.02 --duration 18 --t0 6 --center-seeds 4 \
  --resume $OUT/ars1s/best_W.npy --seed 8
# 3) build final.pt with the narrow top-speed gate
OUT=$OUT python - <<'PY'
import os, sys, numpy as np; sys.path.insert(0, "sprint9"); import residual
d = os.path.join(os.environ["OUT"], "ars8L"); z = np.load(f"{d}/norm.npz"); W = np.load(f"{d}/best_W.npy")
residual.build("submission/final.pt", "final_sprint9.pt", W, z["mu"], z["sd"], np.array(residual.DEFAULT_LIMIT),
               gate_lo=8.49, gate_span=0.01)
PY
# 4) acceptance test
python sprint9/dash_score.py --out $OUT/gate/flat --seeds 42 43 44 45 46 --workers 32 base=submission/final.pt new=final_sprint9.pt
python sprint9/dash_score.py --out $OUT/gate/p5 --seeds 42 43 44 --workers 32 --payload-kg 5 base=submission/final.pt new=final_sprint9.pt
python sprint9/dash_score.py --out $OUT/gate/p10 --seeds 42 43 44 --workers 32 --payload-kg 10 base=submission/final.pt new=final_sprint9.pt
