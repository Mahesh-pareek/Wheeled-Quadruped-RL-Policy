"""Independent sprint qualification with explicit fresh seeds and failure gates."""
import argparse
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import torch
import mujoco
from sprint_search import rollout, sc


def cases(final=False, seeds=None):
    jobs = []
    def add(name, **kw):
        speed = kw.pop("speed", 8.0)
        jobs.append(sc._job(name, "dash", speed, kw.pop("duration", 35), stop_at_x=100.0,
                           stand=kw.pop("stand", 0.0), ramp=kw.pop("ramp", 0.0),
                           steer=kw.pop("steer", False), **kw))
    add("nominal_immediate", gait_diagnostics=True)
    add("nominal_ramp", stand=.5, ramp=1.)
    add("nominal_driver", stand=.5, ramp=1., steer=True)
    for speed in (6.0,6.25,6.5,6.75,7.,7.6):
        add(f"gate_speed_{speed}", speed=speed, stand=.5, ramp=1.)
    if seeds is None:
        seeds = [3001,3203,3407,3607,3803] if final else [1601,1801]
    for seed in seeds:
        add(f"jitter_{seed}", seed=seed, initial_joint_jitter=.01)
        add(f"noise_delay_{seed}", seed=seed, noise=True, delay_ticks=1, steer=True, stand=.5, ramp=1.)
    for pos, label in [((0,0,.14),"center"), ((.07,.07,.14),"front"), ((-.07,-.07,.14),"rear")]:
        add(f"loaded_fast_{label}", payload_kg=5., payload_pos=pos, steer=True, stand=.5, ramp=1.)
    add("low_friction_fast", mu=.4, steer=True, stand=.5, ramp=1.)
    add("rough_fast", terrain="lane:0.1", steer=True, stand=.5, ramp=1., duration=45)
    for mass in (0.,5.):
        jobs.append(sc._job(f"stop_restart_load{mass}", "transition", 0., 28, payload_kg=mass,
            payload_pos=(.07,.07,.14), stand=0., ramp=0.,
            vx_events=[(0,3,0.),(3,8,8.),(8,12,2.),(12,17,8.),(17,22,0.),(22,28,-.5)]))
    if final:
        for seed in seeds:
            for pos,label in [((.07,.07,.14),"front"), ((-.07,-.07,.14),"rear")]:
                add(f"robust_load_{label}_{seed}", speed=5.5, seed=seed, payload_kg=5., payload_pos=pos,
                    initial_joint_jitter=.01, stand=.5, ramp=1.)
        jobs.append(sc._job("sustained_30s", "dash", 8., 30., stand=0., ramp=0., steer=False,
            stop_at_x=1000.))
    return jobs


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--policies",type=Path,nargs="+",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--final",action="store_true")
    p.add_argument("--names",nargs="*")
    p.add_argument("--seeds",nargs="+",type=int)
    args=p.parse_args()
    if args.out.exists(): raise FileExistsError(args.out)
    args.out.mkdir(parents=True)
    jobs=cases(args.final,args.seeds)
    for job in jobs: job["guard_diagnostics"] = True
    if args.names: jobs=[j for j in jobs if j["name"] in args.names]
    for terrain in {j["terrain"] for j in jobs}: sc._scene_path(terrain)
    metadata={"torch":torch.__version__,"mujoco":mujoco.__version__,"lane_half_m":5.,
        "policies":{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in args.policies},
        "evaluation_sha256":hashlib.sha256(Path(sc.__file__).read_bytes()).hexdigest(),
        "robot_sha256":hashlib.sha256((sc.SCENE_DIR/'dhav1w.xml').read_bytes()).hexdigest(),
        "jobs":jobs,"selection_target":"at least 7.6 m/s sustained world-forward speed; report body speed separately"}
    (args.out/'metadata.json').write_text(json.dumps(metadata,indent=2))
    start=time.monotonic();rows=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(rollout,p.resolve(),j) for p in args.policies for j in jobs]
        for f in as_completed(futures):
            row=f.result();rows.append(row)
            with (args.out/'runs.jsonl').open('a') as out: out.write(json.dumps(row)+'\n')
            print(json.dumps({k:row.get(k) for k in ['policy','name','steady_forward_world_mps','steady_vx','fell','fall_reason','lost_lane','dash_time','max_abs_y']}),flush=True)
    (args.out/'summary.json').write_text(json.dumps({"runs":rows,"elapsed_s":time.monotonic()-start},indent=2))


if __name__=='__main__': main()
