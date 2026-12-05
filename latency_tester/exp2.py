import sys, os, time, torch
MODEL=sys.argv[1]; NIT=int(sys.argv[2]) if len(sys.argv)>2 else 800
torch.set_num_threads(1); torch.set_num_interop_threads(1)
SEG=[(0,0,0,100),(8.5,0,0,900),(0,0,0,400),(0,0.5,0,300),(0,0,1.0,300),(1.2,0.5,0,300),(-1.0,0,0,300),(3.0,0,0.8,400)]
g=torch.Generator().manual_seed(0); xs=[]
for vx,vy,wz,n in SEG:
    for _ in range(n):
        x=0.02*torch.randn(1,360,generator=g)
        for f in range(6): x[0,3*f:3*f+3]=torch.tensor([vx,vy,wz]); x[0,36+3*f+2]=-1.0
        xs.append(x)
def bench(label, ctx, setup=None):
    try:
        if setup: setup()
        m=torch.jit.load(MODEL).eval(); m.reset()
        with ctx():
            for x in xs[:150]: m(x)
            m.reset(); ts=[]
            for x in xs[100:100+NIT]:
                t=time.perf_counter_ns(); m(x); ts.append((time.perf_counter_ns()-t)/1e6)
        t=torch.tensor(ts); print(f"{label:34s} p50 {t.median():.3f} p90 {torch.quantile(t,.9):.3f} p99 {torch.quantile(t,.99):.3f} max {t.max():.2f}",flush=True)
    except Exception as e: print(label,'FAILED',str(e)[:90],flush=True)
bench('no_grad (current bench.py)', torch.no_grad)
bench('inference_mode', torch.inference_mode)
torch.backends.mkldnn.enabled=False
bench('inference_mode + mkldnn off', torch.inference_mode)
torch.backends.mkldnn.enabled=True
import contextlib
bench('inference_mode + 1 bailout', torch.inference_mode, lambda: torch.jit.set_fusion_strategy([('STATIC',1)]))
bench('inference_mode + dynamic 0', torch.inference_mode, lambda: torch.jit.set_fusion_strategy([('DYNAMIC',1)]))

import contextlib
def _fd(): print('flush_denormal supported:', torch.set_flush_denormal(True))
bench('inference_mode + flush_denormal', torch.inference_mode, _fd)
torch.set_flush_denormal(False)
def _pin():
    n=os.cpu_count(); os.sched_setaffinity(0,{n-1}); print('pinned to core',n-1)
bench('inference_mode + pin last core', torch.inference_mode, _pin)
os.sched_setaffinity(0,set(range(os.cpu_count())))
