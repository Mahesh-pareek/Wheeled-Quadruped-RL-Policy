"""Six-parameter sensor-only residual impedance around the frozen teacher."""
from pathlib import Path
import sys
import json
import torch
from torch import nn
from observation import ObservedTeacher

class Controller(nn.Module):
    def __init__(self,teacher,parameters):
        super().__init__();self.observer=ObservedTeacher(teacher)
        self.register_buffer('theta',torch.as_tensor(parameters,dtype=torch.float32).clamp(-1,1))
        self.register_buffer('scale',torch.tensor([.125,.25,.25,10.]*4))
        self.register_buffer('types',torch.tensor([0,1,2,0]*4))
        self.register_buffer('legs',torch.tensor([1.,1.,1.,0.]*4))
        cfg=json.loads((Path(__file__).resolve().parent/'clamp_consts.json').read_text())
        default=torch.tensor(cfg['default']);scale=torch.tensor(cfg['scale'])
        self.register_buffer('lo',(torch.tensor(cfg['target_lo'])-default)/scale)
        self.register_buffer('hi',(torch.tensor(cfg['target_hi'])-default)/scale)
    def forward(self,obs:torch.Tensor)->torch.Tensor:
        base=self.observer(obs);f=self.observer.features
        error=base*self.scale-obs[:,134:150];dq=obs[:,230:246]/.05
        # Fixed simulator PD stays untouched. This target correction implements
        # a small virtual change in stiffness/damping, applied before the same
        # delay/hold and physical motor law as the teacher.
        kp_change=.1*self.theta[:3][self.types]
        kd_change=.3*self.theta[3:][self.types]
        position_correction=(kp_change*error-kd_change*dq/40.).clamp(-.03,.03)
        delta=position_correction/self.scale*self.legs*f[:,376:377]
        # No static request-feasibility guarantee is asserted: evaluate complete
        # delayed closed-loop trajectories, including overrequests and transitions.
        lower=torch.minimum(self.lo-base,torch.zeros_like(base))
        upper=torch.maximum(self.hi-base,torch.zeros_like(base))
        return base+torch.maximum(torch.minimum(delta,upper),lower)
    @torch.jit.export
    def reset(self):self.observer.reset()
