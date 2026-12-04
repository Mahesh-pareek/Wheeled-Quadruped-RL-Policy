"""Train a small ensemble from simulator labels; keep trajectory-level validation."""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'scripts'))
from iterations.stride_control.traction import TractionClassifier
from sim2sim_mujoco_dhav1w import term_major_from_step_major


def main():
    p=argparse.ArgumentParser();p.add_argument('--runs',nargs='+',type=Path,default=[])
    p.add_argument('--dataset',type=Path)
    p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    if args.out.exists():raise FileExistsError(args.out)
    torch.set_num_threads(2)
    groups=[];manifest=[]
    if args.dataset:
        if args.runs:raise ValueError('Choose recorded runs or the preserved dataset')
        with np.load(args.dataset,allow_pickle=False) as data:
            offset=0
            for count in data['sizes']:
                stop=offset+int(count)
                groups.append((data['x'][offset:stop].copy(),data['y'][offset:stop].copy()))
                offset=stop
            manifest=json.loads(str(data['sources']))
    for root in args.runs:
        for path in sorted(root.glob('cases/*/streams/policy.csv')):
            name=path.parents[1].name
            match=re.search(r'mu(\d+)-(\d+)',name)
            if match is not None:
                mu=float(match[1]+'.'+match[2])
            elif 'nominal_fast' in name:
                mu=.8
            elif 'sand_long' in name:
                mu=.52
            else:
                continue
            label=float(mu>=.3)
            with path.open() as f:
                rows=[r for i,r in enumerate(csv.DictReader(f)) if i%4==0]
            recorded=np.array([[float(r[f'hist_{i}']) for i in range(360)] for r in rows],dtype=np.float32)
            # The replay recorder stores newest-first frames. The deployed
            # policy consumes oldest-first history grouped by observation term.
            data=np.stack([term_major_from_step_major(row,60,True) for row in recorded])
            groups.append((data,np.full((len(data),1),label,dtype=np.float32)))
            manifest.append(dict(path=str(path.resolve().relative_to(ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),label=label,rows=len(data)))
    if len(groups)<12:raise ValueError('Need at least 12 complete trajectories')
    # Entire trajectories are held out. These are calibration cases, not the
    # independent closed-loop qualification suite used for final acceptance.
    valid_ids=[i for i in range(len(groups)) if i%4==2]
    train_ids=[i for i in range(len(groups)) if i not in valid_ids]
    def join(ids):return tuple(torch.from_numpy(np.concatenate([groups[i][j] for i in ids])) for j in (0,1))
    x,y=join(train_ids);vx,vy=join(valid_ids)
    mean=x[:,18:246].mean(0);scale=x[:,18:246].std(0).clamp(min=.05)
    states=[];reports=[]
    for seed in [7611,7613,7619]:
        torch.manual_seed(seed);model=TractionClassifier(mean,scale)
        optimizer=torch.optim.Adam(model.parameters(),lr=.002)
        for epoch in range(160):
            order=torch.randperm(len(x))
            for start in range(0,len(x),512):
                ids=order[start:start+512]
                prediction=model(x[ids]).clamp(1e-6,1.-1e-6)
                # False safe predictions cost more than conservative fallback.
                loss=torch.nn.functional.binary_cross_entropy(prediction,y[ids],weight=torch.where(y[ids]>0,1.,3.))
                optimizer.zero_grad();loss.backward();optimizer.step()
        model.eval()
        with torch.inference_mode():
            pred=model(vx)
            reports.append(dict(seed=seed,accuracy=float(((pred>.5)==(vy>.5)).float().mean()),
                false_safe_samples=int(((pred>.995)&(vy<.5)).sum()),
                safe_confident_fraction=float((pred[vy>.5]>.995).float().mean())))
        states.append(model.state_dict())
    args.out.mkdir(parents=True)
    np.savez_compressed(args.out/'dataset.npz',x=np.concatenate([g[0] for g in groups]),
        y=np.concatenate([g[1] for g in groups]),sizes=np.array([len(g[0]) for g in groups]),
        sources=np.array(json.dumps(manifest)))
    torch.save(dict(format='stride_traction_ensemble_v1',models=states),args.out/'gate.pt')
    (args.out/'training.json').write_text(json.dumps(dict(sources=manifest,validation_group_ids=valid_ids,
        reports=reports,training_samples=len(x),validation_samples=len(vx),epochs=160,
        history_conversion='step_major_newest_first to term_major_oldest_first using deployment converter',
        features='existing gyro, gravity, joint position and velocity histories; no simulator truth at inference'),indent=2))
    print(json.dumps(reports))


if __name__=='__main__':main()
