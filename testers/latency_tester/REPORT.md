# Version 5 policy latency: profiling report

This report profiles version 5's build. For the final `final.pt` on the Pi 4B (torch 2.13: p50 11.46 ms, p99 13.19 ms) see the repository README, "Low-latency run".

Target: Raspberry Pi 4 (Cortex-A72, torch 2.15 cpu, 1 thread), 50 Hz control, budget 20 ms.
Policy: `submission/final.pt`. The measured numbers below come from an earlier op-cut build whose op cuts this policy already contains; the speedup comes from the runner settings, not from a different file.

## Result on the Pi (measured)
| setup | p50 | p99 | max |
|---|---|---|---|
| original, `no_grad`, oneDNN on (May run, 3000 calls) | 47.3 ms | 71.4 ms | 135 ms |
| optimized, `no_grad`, oneDNN on | 36.9 | 47.9 | 68 |
| optimized, `inference_mode`, oneDNN on | 34.9 | 43.3 | 49 |
| optimized, `inference_mode`, **oneDNN off** | **8.6** | **10.4** | **10.9** |
| optimized + flush_denormal / pin to one core / executor settings | 33-35 | 35-50 | 38-58 |

(Optimized rows: 500 calls each, from `exp2.py` run on the Pi on 1 Dec 2026; the raw log was not kept.) Not yet measured on the Pi: original with oneDNN off,
long 3000-call runs, strace/perf counters, per-line op profile (the Pi went to charge; `testers/latency_tester/remote_runner2.sh` runs them).

## Bottlenecks (in order)
1. **oneDNN (`torch.backends.mkldnn`) on tiny addmm calls on the Pi**: about 4x. Off: 34.9 -> 8.6 ms. Fix: `torch.backends.mkldnn.enabled = False`.
2. **Op count / dispatch.** 3,788 aten ops per step, mostly tiny tensors. Cut to 1,724 (-54%), laptop p50 1.05 -> 0.62 ms.
   Done in `final_policy/blocks.py`: `StrideV3` guard logic and the heading-filter ticks of unused nets in Python floats;
   `robust`/`sprint` only tick their filters when their output is unused; `backfilled()`/tick checks via one `torch.equal` or a list; `GyroCal` in floats.
3. **Autograd overhead**: use `torch.inference_mode()`, not `no_grad` (-17%).
4. **First inference ~27 s on the Pi** (TorchScript profiling): warm up before the control loop.
5. Remaining op budget: Linear 230 ops (1.06 ms laptop), `Clamp` 145, `SlowOrStride` 80, `GyroCal` 75, `StrideV3` 74, `Unstick` 66.

## OS-level profile (laptop, optimized policy, 1 thread)
- Back-to-back 1,200 calls: p50 0.69, p99 0.76, max 1.9 ms; paced 50 Hz: p50 1.5, p99 2.3, max 3.1 ms. 0 calls over 20 ms.
- In the call loop: sys time 0.001 s over 1,200 calls, 0 voluntary context switches, 147 involuntary, 7 minor faults, 0 major faults.
- `strace -c -f` (whole process, mostly startup/profiler): `futex` waits dominate wall time; `brk` 22k, `newfstatat` 36k, `ioctl` 2.5k (mostly ENOTTY), `munmap` 1.5k, `read` 5.5k. None run inside the per-step loop. The step is user-space dispatch-bound, not syscall-bound.
- Paced steps are ~2x slower than back-to-back (CPU idles in the sleep: cold caches / lower clock).

## Equivalence
Optimized vs original over 3,072 stateful stress steps (0-9 m/s, reverse, sideways, turn, pose, gyro shoves):
max action difference 1.35e-3, median 1e-6, p99 3.6e-4, no drift. (Float64 scalar logic vs float32 tensors; accepted tolerance.)

## Deploy changes
`torch.backends.mkldnn.enabled = False`; `torch.inference_mode()`; warm up (first inference) before the loop. `submission/load_low_latency.py` does all three for `submission/final.pt`.
