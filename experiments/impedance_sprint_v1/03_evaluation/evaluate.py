"""Frozen-candidate independent comparison against pinned PR44; no fitting."""
import json,hashlib,multiprocessing as mp,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import torch
HERE=Path(__file__).resolve().parent;ROOT=HERE;OUT=HERE/'validation_results'
from metrics import Env
PACKAGES={'pr44':HERE/'reference_pr44','proposal':HERE.parent/'submission'}
class Sink:
    def writerow(self,row):pass

def cases():
    base=dict(duration_s=10.,cmd_vel=[8.5,0,0],payload_kg=0.,payload_com_x=0.,payload_com_y=0.,payload_com_z=.1,friction_scale=1.)
    out=[]
    for seed in [71007,109007]:
        for load in [0.,5.]:out.append((dict(base,id=f'dash_{int(load)}kg',payload_kg=load,payload_com_x=.07 if load else 0.,payload_com_y=.07 if load else 0.),seed))
    for mode,command in [('stop',[0,0,0]),('turn',[6.5,0,.5])]:out.append((dict(base,id=mode,command_timeline=[dict(time_s=0,cmd_vel=[8.5,0,0]),dict(time_s=7,cmd_vel=command)]),71007))
    for load in [0.,10.]:out.append((dict(base,id=f'push_{int(load)}kg',cmd_vel=[0,0,0],payload_kg=load,push_force_n=600),71007))
    for load in [0.,5.]:out.append((dict(base,id=f'lowgrip_{int(load)}kg',friction_scale=.5,payload_kg=load,payload_com_x=.07 if load else 0.,payload_com_y=.07 if load else 0.),71007))
    out.append((dict(base,id='rolling_3mps',cmd_vel=[3,0,0]),71007));return out

def run(task):
    case,seed,arm=task;torch.set_num_threads(1);package=PACKAGES[arm]
    env=Env(ROOT,package,ROOT/'geometry.npz',stop_on_failure=True);env.writer=Sink()
    env.reset(case,seed=seed);done=False
    while not done:_,_,done,_=env.step(np.zeros(16,dtype=np.float32))
    rows=[r for r in env.rows if r['time']>=2.]
    d=dict(case=case,seed=seed,arm=arm,sha256=hashlib.sha256((package/'final.pt').read_bytes()).hexdigest(),
           failed=env.failed,reason=env.failure_reason,end_s=float(env.context.data.time),
           mean_vx_after2=float(np.mean([r['vx'] for r in rows])),vy_rms_after2=float(np.sqrt(np.mean([r['vy']**2 for r in rows]))),
           tracking_rms_after2=float(np.sqrt(np.mean([r['tracking'] for r in rows]))),peak_roll_deg=env.roll,peak_pitch_deg=env.pitch,
           max_vx_after2=max(r['vx'] for r in rows),joint_stop_violation_rad=env.stop_violation,motor_effort_proxy=env.motor_side_sum/env.n,
           peak_request_excess_Nm=env.peak.tolist(),excess_gt5_fraction=(env.excess/env.n).tolist())
    (OUT/f"{case['id']}_s{seed}_{arm}.json").write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d),flush=True);return d

if __name__=='__main__':
    OUT.mkdir(exist_ok=False)
    tasks=[(c,s,a) for c,s in cases() for a in ['pr44','proposal']]
    with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context('spawn'),max_tasks_per_child=1) as p:results=list(p.map(run,tasks))
    (OUT/'RESULTS.json').write_text(json.dumps(results,indent=2)+'\n')
    (OUT/'DONE.json').write_text(json.dumps(dict(complete=True,policy_fitted=False,qualified_for_hardware=False,cases=11,rollouts=len(results),failures=[dict(case=r['case']['id'],seed=r['seed'],arm=r['arm'],reason=r['reason']) for r in results if r['failed']]),indent=2)+'\n')
