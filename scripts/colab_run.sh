#!/bin/bash
# Round 5.1 on one GPU without the cluster container (Google Colab or any CUDA machine with requirements.txt installed).
# Same steps as scripts/r51_job.pbs: a copy of r41's code tree per net, the hand-over layer, r41's checkpoint as warm start.
#   bash scripts/colab_run.sh <gallop|gallop_lo|robust|sprint> <time|full> [iters] [envs]
#   time: a short timing run (default 30 iterations, run name *_time; the full run never resumes from it)
#   full: the real run (default iterations as r41: 601, sprint 801)
#   WORK=<folder> sets where the tree copies and logs go (default /content/r51 on Colab, else ./work in this folder).
set -euo pipefail
PKG="$(cd "$(dirname "$0")/.." && pwd)"
NET=$1 MODE=$2
case "$NET" in gallop|gallop_lo) TREE=gallop; E=4096; N=601 ;; robust) TREE=stride; E=1024; N=601 ;; sprint) TREE=stride; E=1024; N=801 ;;
  *) echo "unknown net $NET"; exit 1 ;; esac
[ "$MODE" = time ] && N=30
N=${3:-$N}; E=${4:-$E}
if [ -z "${WORK:-}" ]; then if [ -d /content ]; then WORK=/content/r51; else WORK="$PKG/work"; fi; fi; T="$WORK/trees/$NET"
mkdir -p "$T/warm_r51" "$T/handover_nets"
cp -r -n "$PKG/code/$TREE"/. "$T"/
cp "$PKG/handover/handover.py" "$T/iterations/handover.py"
cp "$PKG/handover/sitecustomize.py" "$T/sitecustomize.py"
cp "$PKG"/handover_nets/*.pt "$T/handover_nets/"
cp -n "$PKG/warm/r41_$NET.pt" "$T/warm_r51/r41_$NET.pt"
case "$TREE" in gallop) cp "$PKG/scripts/r51_gallop.sh" "$T/scripts/r51.sh" ;; *) cp "$PKG/scripts/r51_stride.sh" "$T/scripts/r51.sh" ;; esac
sha256sum "$T/warm_r51/r41_$NET.pt" | cut -c1-16
if [ "$MODE" = time ]; then export CHAIN_TAG="r51_${NET}_time" RUN="r51_${NET}_time"; else export CHAIN_TAG="r51_$NET" RUN="r51_$NET"; fi
export DHAV_REPO="$T" PYTHONPATH="$T" PYTHONUNBUFFERED=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl
cd "$T"
# the hook must install before any training starts
XTHO_NET=$NET XTHO_NETS="$T/handover_nets" python -c "import mjlab.rl.vecenv_wrapper as v; assert getattr(v.RslRlVecEnvWrapper, '_ho_installed', False), 'hand-over hook not installed'; print('[colab_run] hand-over hook OK')"
echo "[colab_run] $(date -Is) net=$NET mode=$MODE iters=$N envs=$E tree=$T"
bash scripts/r51.sh "$NET" "$E" cuda:0 "$N" 2>&1 | tee -a "$WORK/${NET}_${MODE}.log"
echo "[colab_run] $(date -Is) done; iteration time: $(grep -E 'Iteration time' "$WORK/${NET}_${MODE}.log" | tail -5 | awk '{print $3}' | tr '\n' ' ')"
