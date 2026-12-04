"""Run a finite environment smoke, then continue its actual last checkpoint."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def stage(source, name, iterations, envs):
    subprocess.run([sys.executable,"scripts/stride_control/stage.py","--source",str(source),
                    "--name",name,"--iterations",str(iterations),"--envs",str(envs)],check=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--name',required=True)
    parser.add_argument('--iterations',type=int,default=600)
    parser.add_argument('--envs',type=int,default=512)
    args=parser.parse_args()
    if Path(args.name).name != args.name:
        raise ValueError('Stage name must be a single path component')
    smoke=args.name+'_smoke40'
    stage(args.source,smoke,40,args.envs)
    source=Path('analysis/stride_control/training')/smoke/'packages/model_39/final_weights.pt'
    if not source.is_file():raise RuntimeError('The completed 40-update smoke checkpoint is missing')
    record=dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                smoke='Training, export reconstruction and evaluation completed. This is an environment smoke, not a policy acceptance test.')
    (Path('job_logs')/f'selection_{args.name}.json').write_text(json.dumps(record,indent=2)+'\n')
    stage(source,args.name+f'_{args.iterations}',args.iterations,args.envs)
