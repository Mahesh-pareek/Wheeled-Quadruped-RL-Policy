"""bench.py pt|onnx <file>: per-step latency (1 thread) over the eqcheck observation stream, and process memory."""
import sys, time, numpy as np
kind, path = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(0)
obs = []
for n in range(2000):
    o = rng.normal(0, 0.3, 360).astype(np.float32); vx = [0, 2, 4, 6, 7.5, 8.5][(n // 300) % 6]
    o[0:18:3] = vx; o[36:54] = np.tile([0, 0, -1], 6) + rng.normal(0, 0.02, 18); obs.append(o)
if kind == "pt":
    import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "submission")); sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    import torch, load_low_latency as L
    m = L.load(path); m.reset()
    xs = [torch.from_numpy(o)[None] for o in obs]
    def step(i):
        with torch.inference_mode():
            return m(xs[i])
else:
    sys.path.insert(0, "."); from onnx_policy import OnnxPolicy
    p = OnnxPolicy(path); p.act(obs[0]); p.reset()
    def step(i):
        return p.act(obs[i])
t = []
for i in range(len(obs)):
    t0 = time.perf_counter(); step(i); t.append(time.perf_counter() - t0)
t = np.array(t[50:]) * 1e3
rss = [l for l in open("/proc/self/status") if l.startswith(("VmRSS", "VmHWM"))]
print(f"{kind}: med {np.median(t):.2f} ms  p99 {np.percentile(t, 99):.2f} ms  p99.9 {np.percentile(t, 99.9):.2f} ms  max {t.max():.2f} ms  | " + " ".join(r.split()[0] + r.split()[1] + "kB" for r in rss))
