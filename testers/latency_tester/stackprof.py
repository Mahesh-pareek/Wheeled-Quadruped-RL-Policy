import torch, sys, collections, re
from torch.profiler import profile, ProfilerActivity
torch.set_num_threads(1)
m=torch.jit.load(sys.argv[1]).eval(); m.reset()
SEG=[(8.5,0,0,300),(2,0,0.5,100)]
g=torch.Generator().manual_seed(0); xs=[]
for vx,vy,wz,n in SEG:
    for _ in range(n):
        x=0.02*torch.randn(1,360,generator=g)
        for f in range(6): x[0,3*f:3*f+3]=torch.tensor([vx,vy,wz]); x[0,36+3*f+2]=-1.0
        xs.append(x)
with torch.inference_mode():
    for x in xs[:250]: m(x)
    with profile(activities=[ProfilerActivity.CPU],with_stack=True,with_modules=True) as p:
        for x in xs[250:300]: m(x)
c=collections.Counter(); t=collections.Counter()
for e in p.events():
    if e.name.startswith('aten::') and getattr(e,'stack',None):
        k=e.stack[0] if e.stack else '?'
        c[k]+=1; t[k]+=e.self_cpu_time_total
for k,v in c.most_common(40): print(f"{v/50:7.1f} ops {t[k]/50:8.1f}us  {k[:110]}")
