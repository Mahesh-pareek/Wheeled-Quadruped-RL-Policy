import sys, json, time, torch, yaml
from pathlib import Path
sys.path.insert(0,'policy'); from tree import build
torch.set_num_threads(1)
dep=yaml.safe_load(open('submission/deploy.yaml')); cons=json.load(open('final_policy/clamp_consts.json'))
SEG=[(0,0,0,100),(8.5,0,0,300),(0,0,0,100),(3.0,0,0.8,100),(5,0,0,100)]
g=torch.Generator().manual_seed(0); xs=[]
for vx,vy,wz,n in SEG:
    for _ in range(n):
        x=0.02*torch.randn(1,360,generator=g)
        for f in range(6): x[0,3*f:3*f+3]=torch.tensor([vx,vy,wz]); x[0,36+3*f+2]=-1.0
        xs.append(x)
from torch.profiler import profile, ProfilerActivity
for name,var in [('full',{}),('-clamp',{'clamp_on':False}),('-rise',{'rise_ramp_on':False}),('-tilt',{'tilt_fix_on':False}),('-gyrocal',{'gyro_cal_on':False}),('-unstick',{'unstick_on':False}),('-headhold',{'head_hold_on':False}),('-all5',{'clamp_on':False,'rise_ramp_on':False,'tilt_fix_on':False,'gyro_cal_on':False,'unstick_on':False,'head_hold_on':False})]:
    m=torch.jit.script(build(Path('final_policy/nets'),dep,cons,var)); m.reset()
    with torch.inference_mode():
        for x in xs[:300]: m(x)
        ts=[]
        for x in xs[300:]:
            t=time.perf_counter_ns(); m(x); ts.append((time.perf_counter_ns()-t)/1e6)
        with profile(activities=[ProfilerActivity.CPU]) as p:
            for x in xs[300:400]: m(x)
    n=sum(e.count for e in p.key_averages() if e.key.startswith('aten::'))/100
    print(f"{name:10s} median {torch.tensor(ts).median():.3f} ms  aten ops/step {n:.0f}",flush=True)
