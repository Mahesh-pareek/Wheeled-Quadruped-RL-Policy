"""Load final_low_latency.pt with the settings that make it fast on a Raspberry Pi 4.

    from load_low_latency import load
    policy = load()                      # warmed up, ready for the control loop
    with torch.inference_mode():
        action = policy(obs)             # obs (1, 360) float32 -> action (1, 16)
"""
from pathlib import Path

import torch


def load(path=None, warmup=3):
    torch.backends.mkldnn.enabled = False   # oneDNN on tiny matmuls is ~4x slower on the Pi (35 -> 8.6 ms)
    torch.set_num_threads(1)
    m = torch.jit.load(str(path or Path(__file__).with_name("final_low_latency.pt")), map_location="cpu").eval()
    with torch.inference_mode():            # lighter than no_grad (-17%)
        for _ in range(warmup):             # the first calls are slow (TorchScript profiling): do them before driving
            m(torch.zeros(1, 360))
    m.reset()                               # warm-up must not leave filter state behind
    return m


if __name__ == "__main__":
    import time
    p = load(); x = torch.zeros(1, 360); t = []
    with torch.inference_mode():
        for _ in range(200):
            t0 = time.perf_counter(); p(x); t.append((time.perf_counter() - t0) * 1e3)
    t.sort(); print(f"p50 {t[100]:.2f} ms  p99 {t[197]:.2f} ms")
