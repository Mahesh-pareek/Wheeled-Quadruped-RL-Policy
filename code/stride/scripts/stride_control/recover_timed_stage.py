"""Continue an interrupted recovery stage from its last atomic saved weights."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from export import export


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--parent-run', type=Path, required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--target-updates', type=int, default=600)
    parser.add_argument('--envs', type=int, default=512)
    args = parser.parse_args()
    if Path(args.name).name != args.name:
        raise ValueError('Stage name must be a single path component')
    checkpoints = [(int(path.stem.split('_')[-1]), path) for path in args.parent_run.glob('model_*.pt')
                   if path.stem.split('_')[-1].isdigit()]
    if not checkpoints:raise RuntimeError('No completed numeric checkpoint to continue')
    iteration, checkpoint = max(checkpoints)
    destination = Path('analysis/stride_control/recovered_parents') / args.name
    export(checkpoint, args.parent_run / 'params', destination,
           symmetry=.5, tau_i=20., yaw_rate_blend=1.)
    remaining = max(0, args.target_updates - (iteration + 1))
    record = dict(parent_run=str(args.parent_run), checkpoint=str(checkpoint),
                  checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                  completed_checkpoint_index=iteration, requested_additional_updates=remaining,
                  continuation='Weights-only warm restart; fresh optimizer and regularizer teacher. Not an exact optimizer-state resume.')
    Path('job_logs').mkdir(exist_ok=True)
    (Path('job_logs') / f'continuation_{args.name}.json').write_text(json.dumps(record, indent=2) + '\n')
    if remaining:
        subprocess.run([sys.executable, 'scripts/stride_control/stage.py',
                        '--source', str(destination / 'final_weights.pt'),
                        '--name', f'{args.name}_remainder{remaining}', '--iterations', str(remaining),
                        '--envs', str(args.envs)], check=True)
    else:
        print('Parent already reached the requested update count; no new training launched.')
