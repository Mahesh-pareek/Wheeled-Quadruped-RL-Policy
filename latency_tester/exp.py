import sys, time, torch
MODEL=sys.argv[1] if len(sys.argv)>1 else 'pr44_final.pt'; NIT=int(sys.argv[2]) if len(sys.argv)>2 else 1500
sys.path.insert(0,'.')
torch.set_num_threads(1); torch.set_num_interop_threads(1)
SEG=[(0,0,0,100),(8.5,0,0,900),(0,0,0,400),(0,0.5,0,300),(0,0,1.0,300),(1.2,0.5,0,300),(-1.0,0,0,300),(3.0,0,0.8,400)]
g=torch.Generator().manual_seed(0); xs=[]
for vx,vy,wz,n in SEG:
    for _ in range(n):
        x=0.02*torch.randn(1,360,generator=g)
        for f in range(6):
            x[0,3*f:3*f+3]=torch.tensor([vx,vy,wz]); x[0,36+3*f+2]=-1.0
        xs.append(x)
def bench(m,label,n=None):
    n=n or NIT
    with torch.inference_mode():
        m.reset()
        for x in xs[:150]: m(x)
        m.reset(); ts=[]
        for x in xs[:n]:
            t=time.perf_counter_ns(); m(x); ts.append((time.perf_counter_ns()-t)/1e6)
    t=torch.tensor(ts); print(f"{label:28s} p50 {t.median():.3f} p90 {torch.quantile(t,.9):.3f} p99 {torch.quantile(t,.99):.3f} max {t.max():.2f}",flush=True)
    return m
m=torch.jit.load(MODEL).eval()
print([n for n,_ in m.named_methods()][:20] if hasattr(m,'named_methods') else '', len(list(m.named_buffers())), 'buffers')
g=m.graph if hasattr(m,'graph') else m.forward.graph
print('top-level nodes', len(list(g.nodes())))
bench(m,'baseline')

def load(): return torch.jit.load(MODEL).eval()
def tryv(label, fn):
    try: bench(fn(), label)
    except Exception as e: print(f"{label:28s} FAILED {type(e).__name__}: {str(e)[:100]}", flush=True)

# executor flags
torch._C._jit_set_profiling_executor(False); torch._C._jit_set_profiling_mode(False)
tryv('legacy executor', load)
torch._C._jit_set_profiling_executor(True); torch._C._jit_set_profiling_mode(True)
tryv('no nnc/nvfuser fusion', lambda: (torch._C._jit_override_can_fuse_on_cpu(False), torch._C._jit_set_texpr_fuser_enabled(False), load())[-1])
def fz():
    m=load(); return torch.jit.freeze(m, preserved_attrs=['reset'])
tryv('freeze', fz)
def fz2():
    m=load(); f=torch.jit.freeze(m, preserved_attrs=['reset']); return torch.jit.optimize_for_inference(f)
tryv('freeze+optimize_for_inference', fz2)
def noprof_run():
    m=load(); torch._C._jit_set_num_profiled_runs(1); torch._C._jit_set_bailout_depth(1); return m
tryv('1 profiled run', noprof_run)
# op-level: how many aten ops executed per step
from torch.profiler import profile, ProfilerActivity
m=load(); m.reset()
with torch.inference_mode():
    for x in xs[:100]: m(x)
    with profile(activities=[ProfilerActivity.CPU]) as p:
        for x in xs[100:300]: m(x)
tot=sum(e.count for e in p.key_averages() if e.key.startswith('aten::'))
print('aten op events/step', tot/200)
