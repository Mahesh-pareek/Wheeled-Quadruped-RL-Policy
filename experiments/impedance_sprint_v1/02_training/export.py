"""Build the policy architecture matching the raw tensor checkpoint."""
import argparse,json,sys
from pathlib import Path
import torch,yaml
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'01_policy'))
from tree import build
from controller import Controller

def construct(parameters):
    deploy=yaml.safe_load((ROOT/'submission/deploy.yaml').read_text())
    constants=json.loads((ROOT/'01_policy/clamp_consts.json').read_text())
    parent=torch.jit.script(build(ROOT/'01_policy/nets',deploy,constants,{'rest_assist_on':True})).eval()
    return Controller(parent,parameters).eval()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--checkpoint',type=Path,default=ROOT/'submission/final_weights.pt');a=p.parse_args()
    torch.set_num_threads(1)
    weights=torch.load(a.checkpoint,map_location='cpu',weights_only=True)
    model=construct(weights['theta']);model.load_state_dict(weights['model_state_dict'],strict=True)
    torch.jit.script(model).save(str(a.output))
