#!/bin/bash
# Latency of final.onnx (onnxruntime) vs final.pt (TorchScript, Pi settings) on this machine. Run on the Pi:  bash run.sh
cd "$(dirname "$0")"
echo "== $(tr -d '\0' < /proc/device-tree/model 2>/dev/null || uname -m)  $(uname -m)  python $(python3 -V 2>&1 | cut -d' ' -f2)"
command -v vcgencmd >/dev/null && echo "== temp $(vcgencmd measure_temp)  throttled $(vcgencmd get_throttled)"
# onnxruntime goes into ./pylib (no venv, no system changes); torch is used only if already installed
export PYTHONPATH="$PWD/pylib${PYTHONPATH:+:$PYTHONPATH}"
P=python3
$P -c "import numpy, onnxruntime" 2>/dev/null || $P -m pip install -q --target pylib onnxruntime || { echo "pip install of onnxruntime failed"; exit 1; }
echo "== onnxruntime $($P -c 'import onnxruntime; print(onnxruntime.__version__)')"
$P bench.py onnx final.onnx
$P -c "import torch" 2>/dev/null || echo "== no torch here: skipping final.pt"
$P -c "import torch" 2>/dev/null && { echo "== torch $($P -c 'import torch; print(torch.__version__)')"; $P bench.py pt final.pt; }
command -v vcgencmd >/dev/null && echo "== after: temp $(vcgencmd measure_temp)  throttled $(vcgencmd get_throttled)"
