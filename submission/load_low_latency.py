"""Run final.pt fast on a Raspberry Pi 4B (with torch 2.13: p50 11.5 ms, p99 13.2 ms per step).

    policy = load()
    with torch.inference_mode():
        action = policy(obs)             # (1, 360) -> (1, 16)
"""
from pathlib import Path

import torch


def load(path=None, warmup=3):
    torch.backends.mkldnn.enabled = False   # oneDNN is slow on our tiny matmuls on the Pi
    torch.set_num_threads(1)                # matrices too small to gain from more threads
    m = torch.jit.load(str(path or Path(__file__).with_name("final.pt")), map_location="cpu").eval()
    with torch.inference_mode():            # warm up: first calls are slow
        for _ in range(warmup):
            m(torch.zeros(1, 360))
    m.reset()                               # clear state left by the warm-up
    return m


if __name__ == "__main__":
    import time
    p = load(); x = torch.zeros(1, 360); t = []
    with torch.inference_mode():
        for _ in range(200):
            t0 = time.perf_counter(); p(x); t.append((time.perf_counter() - t0) * 1e3)
    t.sort(); print(f"p50 {t[100]:.2f} ms  p99 {t[197]:.2f} ms")
