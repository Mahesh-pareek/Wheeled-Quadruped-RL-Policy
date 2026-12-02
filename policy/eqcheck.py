"""eqcheck.py <old policy.pt> <new policy.pt>: step both on the same varied synthetic observations (0-9 m/s, brake, turn in
place, sideways, reverse, pose, periodic gyro/tilt spikes); print max |action diff| (must be 0 for a no-behaviour change)
and per-speed latency (1 thread, median / p99 ms)."""
import sys, time, torch, numpy as np
torch.set_num_threads(1)
A = torch.jit.load(sys.argv[1]).eval(); B = torch.jit.load(sys.argv[2]).eval()
rng = np.random.default_rng(0)
segs = [(0,0,0,0,2),(1,0,0,0,3),(2,0,0,0,3),(4,0,0,0,3),(6,0,0,0,3),(7.5,0,0,0,3),(8.5,0,0,0,4),(0,0,0,0,3),
        (0,0,1.0,0,3),(0.3,0,-1.0,0,3),(0,0.8,0,0,2),(-1,0,0,0,2),(0,0,0,-0.06,2),(0,0,0,0.05,2),(3,0,0.5,0,3),
        (9,0,0,0,4),(2,0,0,0,3),(5,0,0.6,0,3),(0,0,0,0,2)]
hist = np.zeros((6, 3)); mx = 0.0; spd = {}; n = 0; first = None
for vx, vy, wz, pose, sec in segs:
    for k in range(int(sec * 50)):
        hist = np.roll(hist, -1, 0); hist[-1] = (vx, vy, wz)
        o = rng.normal(0, 0.3, 360)
        o[0:18] = hist.reshape(-1)
        big = (n % 173) < 6
        o[18:36] = rng.normal(0, 0.1 if not big else 3.0, 18)
        o[36:54] = np.tile([0, 0, -1], 6) + rng.normal(0, 0.02 if not big else 0.3, 18)
        o[357:360] = [pose, 0, 0]
        x = torch.tensor(o, dtype=torch.float32)[None]
        with torch.no_grad():
            t0 = time.perf_counter(); a = A(x); t1 = time.perf_counter(); b = B(x); t2 = time.perf_counter()
        d = float((a - b).abs().max()); mx = max(mx, d)
        if d > 0 and first is None: first = (n, vx, vy, wz, pose)
        spd.setdefault(vx, [[], []]); spd[vx][0].append(t1 - t0); spd[vx][1].append(t2 - t1); n += 1
print(f"steps {n}  max|diff| {mx:.3g}" + (f"  first diff at step/cmd {first}" if first else ""))
print("vx   old med/p99 ms   new med/p99 ms")
for v, (x, y) in sorted(spd.items()):
    x = np.array(x) * 1e3; y = np.array(y) * 1e3
    print(f"{v:4}  {np.median(x):.2f}/{np.percentile(x, 99):.2f}   {np.median(y):.2f}/{np.percentile(y, 99):.2f}")
