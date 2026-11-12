"""Matched constraint-first screening; no evaluator or robot changes."""
import argparse, csv, json, os, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import numpy as np
import torch
from speed_campaign import candidate, sha, ROOT
from scripts.stride_control.export_traction import build_traction
from iterations.stride_control.feasible import LaunchRamp


def evaluate(policy, out, command=8.5, seed=53101, duration=12., dt=.005, payload=0., scenario_extra=None):
    out=Path(out); out.mkdir(parents=True,exist_ok=False)
    scene=dict(id='constraint_dash', category='dash',
        model='xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml',
        cmd_vel=[command,0.,0.], duration_s=duration, sim_timestep=dt,
        impratio=100 if dt<.005 else 10, terminate_on_safety=True,
        target_distance_m=100., payload_kg=payload, payload_com_x=0.,payload_com_y=0.,payload_com_z=.14,
        friction_scale=1., coverage_bounds_m=[-1.,105.,-5.,5.])
    scene.update(scenario_extra or {})
    if scene.get('target_distance_m') is None:
        scene.pop('target_distance_m',None)
    suite=out/'suite.json'; suite.write_text(json.dumps(dict(schema_version=3,name='constraint campaign',scenarios=[scene]),indent=2))
    with (out/'execution.log').open('w') as log:
        subprocess.run([sys.executable,'-m','backtester','--policy',str(policy),'--deploy-cfg',str(policy.with_name('deploy.yaml')),
            '--suite',str(suite),'--mode','nominal','--seed',str(seed),'--out',str(out/'output')],
            cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    summary=next((out/'output/cases').glob('*/case_summary.json'))
    s=json.loads(summary.read_text()); m=s['mission_metrics']; pj=s['metrics']['per_joint']
    a=np.genfromtxt(summary.parent/'analysis/mission.csv',delimiter=',',names=True)
    t,x=a['time_s'],a['world_x_m']; window=min(4.,t[-1]-t[0])
    speed=(x[-1]-np.interp(t[-1]-window,t,x))/max(window,1e-9)
    row=dict(policy=str(policy.relative_to(ROOT)),policy_sha256=sha(policy),command=scene['cmd_vel'][0],seed=seed,payload=scene['payload_kg'],
        dt=scene['sim_timestep'],duration=float(t[-1]-t[0]),speed=float(speed),progress=m['useful_progress_m'],finish=m.get('finish_100m_s'),
        safe=m['safety_pass'],mission=m['mission_success'],reasons=m['failure_reasons'],mission_reasons=m['mission_failure_reasons'],
        vy=m['vy_rmse_mps'],yaw=m['yaw_rmse_radps'],excursion=m['lateral_excursion_m'],tilt=m['max_tilt_deg'],
        sat_max=max(v['saturated_frac'] for v in pj.values()),sat_mean=float(np.mean([v['saturated_frac'] for v in pj.values()])),
        speed_ratio_max=max(v['dq_peak_frac_of_no_load'] for v in pj.values()),
        wheel_operating_speed_ratio_max=max(v['dq_peak_frac_of_no_load']*45./40.
            for name,v in pj.items() if 'wheel' in name),
        wheel_over_40_fraction=m['wheel_over_40_radps_fraction'],
        joint_violation=m['joint_limit_violation_max_rad'],
        unmet_peak=max(v['unmet_torque_peak'] for v in pj.values()),
        torque_rms_frac_max=max(v['tau_rms']/v['tau_limit'] for v in pj.values()),
        power_mean_w=s['metrics']['totals']['mech_power_mean_W'],
        power_peak_w=s['metrics']['totals']['mech_power_peak_W'],
        realised_torque_error=s['metrics']['realised_torque_check']['max_abs_diff'],
        thermal_model=s['metrics']['electrical'],
        report=str(summary.relative_to(ROOT)),
        per_joint={k:{f:v[f] for f in ('saturated_frac','dq_peak_frac_of_no_load','unmet_torque_mean','min_margin_to_stop','tau_rms','tau_peak','tau_limit')} for k,v in pj.items()})
    row['constraint_pass']=bool(row['safe'] and row['vy']<=.15 and row['yaw']<=.2 and row['sat_max']<.2
        and row['speed_ratio_max']<=1.0 and row['wheel_operating_speed_ratio_max']<=1.0 and row['joint_violation']<=.001)
    row['qualification_pass']=bool(row['constraint_pass'] and row['mission'])
    # Penalize every unmet constraint, retaining all separate measurements.
    violations=max(0,row['vy']/.15-1)+max(0,row['yaw']/.2-1)+max(0,row['sat_max']/.2-1)+4*max(0,row['speed_ratio_max']-1)+4*max(0,row['wheel_operating_speed_ratio_max']-1)+20*row['joint_violation']
    row['score']=row['speed']-3*violations-(100 if not row['safe'] else 0)
    (out/'result.json').write_text(json.dumps(row,indent=2)+'\n')
    return row


def trial(source,out,index,cfg,duration):
    torch.set_num_threads(1)
    policy=candidate(source,out/'packages'/f'{index:03d}',cfg)
    if cfg.get('diagnostic_sprint_only'):
        bundle=torch.load(policy.with_name('final_weights.pt'),map_location='cpu',weights_only=False)
        model=build_traction(bundle).sprint.eval()
        if cfg.get('launch_ramp_s'):
            model=LaunchRamp(model,cfg['launch_ramp_s'])
        scripted=torch.jit.script(model);scripted.reset();scripted.save(str(policy))
        manifest=json.loads(policy.with_name('manifest.json').read_text())
        manifest.update(diagnostic_sprint_only=True,policy_sha256=sha(policy),status='raw sprint diagnostic; full controller integration required')
        policy.with_name('manifest.json').write_text(json.dumps(manifest,indent=2))
    row=evaluate(policy,out/'runs'/f'{index:03d}',duration=duration)
    row.update(index=index,config=cfg)
    return row


def main():
    p=argparse.ArgumentParser();p.add_argument('--configs',type=Path,required=True);p.add_argument('--source',type=Path,default=Path('submission'))
    p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4);p.add_argument('--duration',type=float,default=12.)
    a=p.parse_args();a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=False)
    cfgs=json.loads(a.configs.read_text());(a.out/'configs.json').write_text(json.dumps(cfgs,indent=2))
    rows=[];start=time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(trial,a.source.resolve(),a.out,i,c,a.duration) for i,c in enumerate(cfgs)]
        for f in as_completed(futures):
            r=f.result();rows.append(r)
            with (a.out/'results.jsonl').open('a') as out:out.write(json.dumps(r)+'\n')
            print(json.dumps({k:r[k] for k in ('index','speed','safe','vy','yaw','sat_max','speed_ratio_max','joint_violation','constraint_pass','score')}),flush=True)
    (a.out/'summary.json').write_text(json.dumps(dict(runs=sorted(rows,key=lambda r:r['score'],reverse=True),elapsed_s=time.monotonic()-start),indent=2)+'\n')


if __name__=='__main__':main()
