"""Minimal runner for final.pt with the settings that make it ~4x faster on a Raspberry Pi 4.

    from load_low_latency import load
    policy = load()                      # warmed up, ready for the control loop
    with torch.inference_mode():
        action = policy(obs)             # obs (1, 360) float32 -> action (1, 16)
"""
from pathlib import Path

import torch


def load(path=None, warmup=3):
    # 1. Turn oneDNN (mkldnn) off. PyTorch uses it to run matrix multiplies on the CPU. Our policy
    #    runs ~1,700 very small multiplies per step; oneDNN's per-call overhead dominates on the Pi,
    #    so the PyTorch default kernels are faster here. This is a global PyTorch setting for this
    #    process only. It changes no weights and no model file.
    torch.backends.mkldnn.enabled = False

    # 2. One CPU thread: the matrices are too small to gain from splitting them across cores.
    torch.set_num_threads(1)

    m = torch.jit.load(str(path or Path(__file__).with_name("final.pt")), map_location="cpu").eval()

    # 3. Warm up: the first calls are slow (TorchScript optimizes on the first runs). Do them now,
    #    before the robot moves, then reset() so the warm-up leaves no filter state behind.
    with torch.inference_mode():
        for _ in range(warmup):
            m(torch.zeros(1, 360))
    m.reset()
    return m


# 4. In the control loop call the policy inside torch.inference_mode() (lighter than no_grad).

if __name__ == "__main__":
    import time
    p = load(); x = torch.zeros(1, 360); t = []
    with torch.inference_mode():
        for _ in range(200):
            t0 = time.perf_counter(); p(x); t.append((time.perf_counter() - t0) * 1e3)
    t.sort(); print(f"p50 {t[100]:.2f} ms  p99 {t[197]:.2f} ms")
