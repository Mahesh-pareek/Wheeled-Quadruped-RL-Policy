"""Learn when to apply the old analytic governor; keep the locomotor frozen."""
import json
from pathlib import Path
import torch
from torch import nn


class ObservedTeacher(nn.Module):
    def __init__(self,teacher):
        super().__init__();self.teacher=teacher
        self.register_buffer('features',torch.zeros(1,377))
    def forward(self,obs:torch.Tensor)->torch.Tensor:
        base=self.teacher(obs)
        bands=self.teacher.inner.inner.inner.inner.inner.inner
        router=bands.outer.inner.m;st=router.fast.m.st
        permitted=float(self.teacher.inner.hist[-1].item())>=7.5 and float(bands.w.item())==0. \
            and float(router.w_last.item())>=.999 and float(st[2].item())>=.999 \
            and float(st[3].item())==0. and float(st[4].item())==0. and float(st[8].item())==0. \
            and bool(torch.all(obs[0,342:360]==0.)) \
            and bool(torch.all(obs[0,1:18:3]==0.)) and bool(torch.all(obs[0,2:18:3]==0.))
        permission=torch.full_like(obs[:,0:1],1. if permitted else 0.)
        self.features.copy_(torch.cat([obs,base,permission],dim=-1))
        return base
    @torch.jit.export
    def reset(self):self.teacher.reset();self.features.zero_()
