"""Run fixed, matched scenarios and retain each constraint independently."""
import argparse,json,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from constraint_campaign import evaluate


def run(policy,out,job):
    job=dict(job);name=job.pop('name')
    r=evaluate(policy,out/name,**job);r['name']=name
    return r


def main():
    p=argparse.ArgumentParser();p.add_argument('--policy',type=Path,required=True);p.add_argument('--jobs',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4)
    a=p.parse_args();a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=False)
    jobs=json.loads(a.jobs.read_text());(a.out/'jobs.json').write_text(json.dumps(jobs,indent=2))
    rows=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(run,a.policy.resolve(),a.out,j) for j in jobs]
        for f in as_completed(futures):
            r=f.result();rows.append(r)
            with (a.out/'results.jsonl').open('a') as stream:stream.write(json.dumps(r)+'\n')
            print(json.dumps({k:r[k] for k in ('name','speed','safe','mission','vy','yaw','sat_max','speed_ratio_max','joint_violation','tilt')}),flush=True)
    (a.out/'summary.json').write_text(json.dumps(dict(runs=rows),indent=2)+'\n')


if __name__=='__main__':main()
