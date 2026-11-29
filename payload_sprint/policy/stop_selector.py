"""Research ablation: use stop expert only near zero forward command."""
import torch
from torch import nn
class StopSelector(nn.Module):
    def __init__(self, moving, stopping):
        super().__init__();self.moving=moving;self.stopping=stopping
    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a=self.moving(obs);b=self.stopping(obs)
        t=(1.-obs[:,15:16].abs()/.5).clamp(0.,1.)
        w=t*t*(3.-2.*t)
        return a+w*(b-a)
    @torch.jit.export
    def reset(self):
        self.moving.reset();self.stopping.reset()
