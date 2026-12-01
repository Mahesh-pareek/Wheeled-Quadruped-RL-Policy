"""One capped, antithetic parameter-space RL attempt; independent validation."""
import hashlib,json,multiprocessing as mp,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import torch
from export import construct
HERE=Path(__file__).resolve().parent;PROJECT=HERE.parent;ROOT=PROJECT/'03_evaluation';OUT=HERE/'search_results'
sys.path.insert(0,str(ROOT))
from metrics import Env
BASE=OUT/'baseline'
SHA='6826f1347e30305e0a88ffe465137cfc575aa34e7bd18fb443d9417c7781f352'
class Sink:
    def writerow(self,row):pass

def export(theta,name):
    folder=OUT/name;folder.mkdir(exist_ok=False)
    model=torch.jit.script(construct(theta)).eval()
    model.save(str(folder/'final.pt'));(folder/'deploy.yaml').write_bytes((PROJECT/'submission/deploy.yaml').read_bytes())
    (folder/'PARAMETERS.json').write_text(json.dumps(list(map(float,theta))))
    return str(folder)

def run(task):
    name,package,load,seed,mode=task;torch.set_num_threads(1)
    case=dict(id=f'{name}_{load}_{mode}_s{seed}',cmd_vel=[8.5,0,0],duration_s=10.,payload_kg=load,
              payload_com_x=.07 if load else 0.,payload_com_y=.07 if load else 0.,payload_com_z=.1,friction_scale=1.)
    if mode!='dash':case['command_timeline']=[dict(time_s=0,cmd_vel=[8.5,0,0]),dict(time_s=7,cmd_vel=[0,0,0] if mode=='stop' else [6.5,0,.5])]
    env=Env(ROOT,Path(package),ROOT/'geometry.npz',stop_on_failure=True);env.writer=Sink()
    env.reset(case,seed=seed);done=False
    while not done:_,_,done,_=env.step(np.zeros(16,dtype=np.float32))
    rows=[r for r in env.rows if r['time']>=2.]
    if not rows:raise RuntimeError('No settled observations')
    d=dict(name=name,load=load,seed=seed,mode=mode,failed=env.failed,reason=env.failure_reason,end_s=float(env.context.data.time),
           vx=float(np.mean([r['vx'] for r in rows])),vy=float(np.sqrt(np.mean([r['vy']**2 for r in rows]))),
           tracking=float(np.sqrt(np.mean([r['tracking'] for r in rows]))),roll=env.roll,pitch=env.pitch,
           peak_vx=max(r['vx'] for r in rows),stop=env.stop_violation,effort=env.motor_side_sum/env.n,
           request_peak=env.peak.tolist(),request_frequency=(env.excess/env.n).tolist())
    (OUT/(case['id']+'.json')).write_text(json.dumps(d,indent=2)+'\n')
    print(json.dumps(d),flush=True);return d

def batch(tasks):
    # New interpreter per simulation: no accumulation of old JIT/MuJoCo contexts.
    with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context('spawn'),max_tasks_per_child=1) as pool:return list(pool.map(run,tasks))

def compare(a,b):
    bad=[]
    if a['failed'] or b['failed'] or b['end_s']<9.999:bad.append('unsafe_or_incomplete')
    if b['mode']=='dash' and b['vx']<.99*a['vx']:bad.append('speed')
    for k,tolerance in [('vy',.02),('tracking',.02),('roll',.5),('pitch',.5),('peak_vx',.05),('stop',.005)]:
        if b[k]>a[k]+tolerance:bad.append(k)
    if np.max(np.array(b['request_peak'])-a['request_peak'])>2:bad.append('peak_request')
    if np.max(np.array(b['request_frequency'])-a['request_frequency'])>.002:bad.append('request_frequency')
    if b['effort']>1.01*a['effort']:bad.append('effort')
    gain=1-b['effort']/a['effort']
    # Signed, scaled episode-return differences for the finite-difference
    # proposal. Promotion always uses the separate hard checks above.
    penalty=max(0,1-b['vx']/max(a['vx'],.1)-.01)*100+max(0,b['vy']-a['vy']-.02)*10+max(0,b['roll']-a['roll']-.5)*.1
    penalty+=max(0,float(np.max(np.array(b['request_frequency'])-a['request_frequency']))-.002)*10
    if a['failed'] or b['failed']:penalty+=100
    return dict(failures=bad,gain=gain,search_return=gain-penalty,baseline=a,candidate=b)

def verify():
    torch.manual_seed(19);teacher=torch.jit.script(construct(np.zeros(6))).eval()
    zero=torch.jit.script(construct(np.zeros(6))).eval()
    active=torch.jit.script(construct(np.array([.5,-.5,.5,.5,-.5,.5]))).eval()
    peak=0.;changed=0
    for tick in range(192):
        x=torch.zeros(1,360);x[:,0:18:3]=8.5;x[:,36:54]=torch.tensor([0.,0.,-1.]*6)
        x[:,134:150]=.01*torch.randn(1,16);x[:,230:246]=.01*torch.randn(1,16)
        with torch.no_grad():a=teacher(x);b=zero(x);c=active(x)
        assert torch.equal(a,b),'Zero-controller parity failed'
        assert torch.equal(c[:,3::4],a[:,3::4]),'Wheel targets changed'
        peak=max(peak,float(((c-a)*active.scale).abs().max()));changed+=int(not torch.equal(c,a))
    assert peak<=.03001 and changed>10,(peak,changed)
    return dict(passed=True,zero_parity_steps=192,active_steps=changed,max_position_correction=peak)

def main():
    torch.set_num_threads(1)
    OUT.mkdir(exist_ok=False);export(np.zeros(6),'baseline');(OUT/'VERIFY.json').write_text(json.dumps(verify(),indent=2))
    baseline=batch([('baseline',str(BASE),load,12042,'dash') for load in [0.,5.]])
    rng=np.random.default_rng(19);directions=rng.normal(size=(4,6));directions/=np.linalg.norm(directions,axis=1,keepdims=True)
    parameters=[sign*.5*d for d in directions for sign in [1,-1]]
    packages=[export(t,f'search_{i}') for i,t in enumerate(parameters)]
    outputs=batch([(f'search_{i}',pkg,load,12042,'dash') for i,pkg in enumerate(packages) for load in [0.,5.]])
    candidates=[];returns=[]
    for i in range(8):
        pairs=[compare(a,b) for a,b in zip(baseline,outputs[2*i:2*i+2])]
        candidates.append(dict(name=f'search_{i}',parameters=parameters[i].tolist(),pairs=pairs));returns.append(np.mean([p['search_return'] for p in pairs]))
    gradient=sum((returns[2*i]-returns[2*i+1])*directions[i] for i in range(4))
    if np.linalg.norm(gradient)>1e-9:
        theta=.5*gradient/np.linalg.norm(gradient);pkg=export(theta,'proposal')
        results=batch([('proposal',pkg,load,12042,'dash') for load in [0.,5.]])
        candidates.append(dict(name='proposal',parameters=theta.tolist(),pairs=[compare(a,b) for a,b in zip(baseline,results)]))
    (OUT/'SEARCH.json').write_text(json.dumps(candidates,indent=2)+'\n')
    eligible=[c for c in candidates if not any(p['failures'] for p in c['pairs']) and np.mean([p['gain'] for p in c['pairs']])>=.03]
    result=dict(qualified=False,pr_updated=False,search_candidates=len(candidates),decision='NO_FEASIBLE_DEVELOPMENT_GAIN',validation_run=False)
    if eligible:
        best=max(eligible,key=lambda c:np.mean([p['gain'] for p in c['pairs']]));cases=[(0.,'dash'),(5.,'dash'),(0.,'stop'),(0.,'turn')]
        tests=batch([(name,pkg,load,71007,mode) for load,mode in cases for name,pkg in [('baseline',str(BASE)),(best['name'],str(OUT/best['name']))]])
        pairs=[compare(tests[i],tests[i+1]) for i in range(0,len(tests),2)]
        passed=not any(p['failures'] for p in pairs) and np.mean([p['gain'] for p in pairs[:2]])>=.03
        result.update(validation_run=True,selected=best['name'],pairs=pairs,decision='PROMISING_REQUIRES_BROAD_VALIDATION' if passed else 'REJECT_HELDOUT')
    (OUT/'DONE.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
