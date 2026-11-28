"""Research action blend; the outer measured-motor clamp remains unchanged."""
import torch
from torch import nn
class SpeedBlend(nn.Module):
    def __init__(self, controlled, faster, fraction: float):
        super().__init__();self.controlled=controlled;self.faster=faster;self.fraction=fraction
    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a=self.controlled(obs);b=self.faster(obs)
        return a+self.fraction*(b-a)
    @torch.jit.export
    def reset(self):
        self.controlled.reset();self.faster.reset()
