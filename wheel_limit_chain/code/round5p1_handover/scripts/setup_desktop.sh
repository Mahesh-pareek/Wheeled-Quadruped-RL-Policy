#!/bin/bash
# One-time setup on a desktop with an NVIDIA GPU (Linux, or WSL2 on Windows: mujoco-warp needs CUDA and a Linux python).
#   bash scripts/setup_desktop.sh            # creates ./.venv with the training container's package versions
# Then: source .venv/bin/activate && bash scripts/run_round5p1.sh gallop time
set -euo pipefail
PKG="$(cd "$(dirname "$0")/.." && pwd)"
PY=${PYTHON:-python3}
# MuJoCo renders through EGL (MUJOCO_GL=egl); minimal CUDA images lack the library
if ! ldconfig -p 2>/dev/null | grep -q "libEGL.so.1"; then
  if [ "$(id -u)" = 0 ]; then apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libegl1 libgl1 libopengl0
  else echo "[setup] libEGL.so.1 missing: install libegl1 libgl1 libopengl0 (sudo apt-get install ...)"; exit 1; fi
fi
"$PY" -m venv "$PKG/.venv"
. "$PKG/.venv/bin/activate"
pip install -U pip wheel
# torch: CUDA 12.8 build (the container had torch 2.11.0+cu128); change the index for another CUDA version
pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
pip install mujoco==3.10.0 mujoco-warp==3.10.0.3 warp-lang==1.15.0 mjlab==1.5.3 rsl-rl-lib==5.4.0 \
            tensordict==0.15.4 tyro==1.0.15 numpy==2.4.6 tensorboard PyYAML scipy
python -c "import torch, mujoco, mjlab, warp; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '-'); print('mujoco', mujoco.__version__)"
echo "[setup] done. Activate with: source $PKG/.venv/bin/activate"
