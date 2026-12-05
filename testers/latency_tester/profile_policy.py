"""Profile one TorchScript policy: latency distribution, per-op CPU time, OS-level counters.
    python3 profile_policy.py <policy.pt> <out.json> [threads]
Sends nothing to motors. Same 360-float obs and scripted drive as pi_bench/bench.py."""
import json, os, resource, sys, time
from pathlib import Path
import torch

pol, out = Path(sys.argv[1]), Path(sys.argv[2])
threads = int(sys.argv[3]) if len(sys.argv) > 3 else 1
if os.environ.get('MKLDNN') == '0':
    torch.backends.mkldnn.enabled = False   # oneDNN is the slow path for tiny addmm on the Pi (see exp2)
torch.set_num_threads(threads); torch.set_num_interop_threads(1)
SEG = [(0,0,0,100),(8.5,0,0,900),(0,0,0,400),(0,0.5,0,300),(0,0,1.0,300),(1.2,0.5,0,300),(-1.0,0,0,300),(3.0,0,0.8,400)]
g = torch.Generator().manual_seed(0); xs = []
for vx, vy, wz, n in SEG:
    for _ in range(n):
        x = 0.02 * torch.randn(1, 360, generator=g)
        for f in range(6):
            x[0, 3*f:3*f+3] = torch.tensor([vx, vy, wz]); x[0, 36+3*f+2] = -1.0
        xs.append(x)

xs = xs[:int(os.environ.get('PROF_N', len(xs)))]
def ru(): r = resource.getrusage(resource.RUSAGE_SELF); return r
def stats(ts):
    t = torch.tensor(ts); q = lambda p: float(torch.quantile(t, p))
    return {k: round(v, 4) for k, v in {"mean": float(t.mean()), "p50": q(.5), "p90": q(.9), "p95": q(.95), "p99": q(.99), "p99.9": q(.999), "max": float(t.max())}.items()} | {"over_20ms": int((t > 20).sum()), "n": len(ts)}

res = {"policy": pol.name, "threads": threads, "cpus": os.cpu_count()}
with torch.no_grad():
    t0 = time.perf_counter(); m = torch.jit.load(str(pol), map_location="cpu").eval(); res["load_s"] = time.perf_counter() - t0
    m.reset(); t0 = time.perf_counter_ns(); m(xs[0]); res["first_call_ms"] = (time.perf_counter_ns() - t0) / 1e6
    for x in xs[:200]: m(x)
    # back-to-back with OS counters
    m.reset(); a = ru(); ts = []; w0 = time.perf_counter()
    for x in xs:
        t0 = time.perf_counter_ns(); m(x); ts.append((time.perf_counter_ns() - t0) / 1e6)
    wall = time.perf_counter() - w0; b = ru()
    res["back_to_back"] = stats(ts)
    res["os"] = {"user_s": b.ru_utime - a.ru_utime, "sys_s": b.ru_stime - a.ru_stime, "wall_s": wall,
                 "vol_ctx_switches": b.ru_nvcsw - a.ru_nvcsw, "invol_ctx_switches": b.ru_nivcsw - a.ru_nivcsw,
                 "minor_faults": b.ru_minflt - a.ru_minflt, "major_faults": b.ru_majflt - a.ru_majflt, "calls": len(xs)}
    # paced at 50 Hz (first 1500 calls)
    m.reset(); ts = []; nxt = time.perf_counter()
    for x in xs[:1500]:
        nxt += 0.02; time.sleep(max(0.0, nxt - time.perf_counter()))
        t0 = time.perf_counter_ns(); m(x); ts.append((time.perf_counter_ns() - t0) / 1e6)
    res["paced_50hz"] = stats(ts)
    # slowest calls: index -> ms (drive phase tells whether spikes are input-dependent)
    # per-op profile
    from torch.profiler import profile, ProfilerActivity
    m.reset()
    with profile(activities=[ProfilerActivity.CPU]) as p:
        for x in xs[:500]: m(x)
    res["top_ops"] = [{"op": e.key, "self_cpu_ms_per_call": round(e.self_cpu_time_total / 1000 / 500, 4),
                       "calls_per_step": round(e.count / 500, 2)}
                      for e in sorted(p.key_averages(), key=lambda e: -e.self_cpu_time_total)[:15]]
out.write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
