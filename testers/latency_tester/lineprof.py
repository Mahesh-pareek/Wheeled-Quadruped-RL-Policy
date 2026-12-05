import sys, json, torch, yaml, collections
from pathlib import Path
sys.path.insert(0,'policy'); from tree import build
from torch.profiler import profile, ProfilerActivity
torch.set_num_threads(1)
dep=yaml.safe_load(open('submission/deploy.yaml')); cons=json.load(open('final_policy/clamp_consts.json'))
m=torch.jit.script(build(Path('final_policy/nets'),dep,cons,{})); m.reset()
xs=[]
for i in range(450):
    x=0.02*torch.randn(1,360)
    v=8.5 if i<300 else 2.0
    for f in range(6): x[0,3*f:3*f+3]=torch.tensor([v,0,0.3 if i>=300 else 0]); x[0,36+3*f+2]=-1.0
    xs.append(x)
with torch.inference_mode():
    for x in xs[:300]: m(x)
    with profile(activities=[ProfilerActivity.CPU],with_stack=True) as p:
        for x in xs[300:350]: m(x)
c=collections.Counter(); t=collections.Counter()
for e in p.events():
    if e.name.startswith('aten::') and e.stack:
        c[e.stack[0]]+=1; t[e.stack[0]]+=e.self_cpu_time_total
print('total ops/step',sum(c.values())/50,' total self us/step',sum(t.values())/50)
for k,v in c.most_common(100000): print(f"{v/50:6.1f} ops {t[k]/50:7.1f}us {k[:100]}")
