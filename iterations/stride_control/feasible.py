"""Policy-side target conditioning; never changes the simulator's motor limits.

Only the sprint expert is conditioned. Input is the existing noisy, scaled
proprioception. A torque reserve at a policy tick is NOT a guarantee between
ticks: qualification measures every physics step, including pre/post requests.
"""
import torch
from torch import nn


class LaunchRamp(nn.Module):
    def __init__(self,core,seconds=1.):
        super().__init__()
        if seconds<=0:raise ValueError('Positive launch ramp required')
        self.core=core;self.seconds=float(seconds)
        self.register_buffer('age',torch.zeros(1))
        self.register_buffer('lags',torch.arange(5,-1,-1)*.02)

    @torch.jit.export
    def reset(self):
        self.core.reset();self.age.zero_()

    def forward(self,obs):
        self.age.add_(.02)
        fraction=((self.age-self.lags)/self.seconds).clamp(0.,1.)
        adjusted=obs.clone()
        adjusted[:,:18:3] *= fraction
        return self.core(adjusted)


class FeasibleTargets(nn.Module):
    def __init__(self, core, reserve=0.0, position_margin=-1.0,
                 smoothing=1.0, yaw_gain=1.0, speed_brake=0.0):
        super().__init__()
        if not 0 <= reserve <= 1 or not 0 < smoothing <= 1:
            raise ValueError('Invalid reserve or smoothing')
        self.core = core
        self.reserve = float(reserve)
        self.position_margin = float(position_margin)
        self.smoothing = float(smoothing)
        self.yaw_gain = float(yaw_gain)
        self.speed_brake = float(speed_brake)
        self.register_buffer('scale', torch.tensor([.125, .25, .25, 10.]).repeat(4))
        self.register_buffer('default', torch.tensor([0., .65, -1.44, 0.]*2 + [0., .87, -1.3752800226211548, 0.]*2))
        self.register_buffer('kp', torch.tensor([40., 40., 40., 0.]).repeat(4))
        self.register_buffer('kd', torch.tensor([1., 1., 1., .5]).repeat(4))
        self.register_buffer('effort', torch.tensor([40., 40., 80., 14.]).repeat(4))
        self.register_buffer('vnl', torch.tensor([19.0315,19.0315,9.51575,45.]).repeat(4))
        self.register_buffer('qlo', torch.tensor([-.8378,-1.7169,-2.8,-1e6]).repeat(4))
        self.register_buffer('qhi', torch.tensor([.8378,2.5758,-.86,1e6]).repeat(4))
        self.register_buffer('raw_demand',torch.zeros(1,16))
        self.register_buffer('conditioned_demand',torch.zeros(1,16))

    @torch.jit.export
    def reset(self):
        self.core.reset()
        self.raw_demand.zero_(); self.conditioned_demand.zero_()

    def forward(self, obs):
        adjusted=obs.clone()
        adjusted[:,20:36:3] *= self.yaw_gain
        action=self.core(adjusted)
        q=obs[:,134:150]+self.default
        dq=obs[:,230:246]/.05
        pos=self.kp>0
        raw_target=action*self.scale+self.default
        raw_tau=torch.where(pos,self.kp*(raw_target-q)-self.kd*dq,self.kd*(raw_target-dq))
        self.raw_demand.copy_(raw_tau)
        action=self.smoothing*action+(1.-self.smoothing)*obs[:,326:342]
        target=action*self.scale+self.default
        if self.position_margin >= 0.:
            target=torch.maximum(torch.minimum(target,self.qhi-self.position_margin),self.qlo+self.position_margin)
        target=torch.where(pos,target,target.clamp(-45.,45.))
        tau=torch.where(pos,self.kp*(target-q)-self.kd*dq,self.kd*(target-dq))
        if self.speed_brake>0.:
            excess=(dq.abs()/self.vnl-.8).clamp(min=0.)
            tau=tau-self.speed_brake*excess*dq.sign()*self.effort
        if self.reserve>0.:
            vc=dq.clamp(-2*self.vnl,2*self.vnl)
            hi=torch.minimum(self.effort*(1.-vc/self.vnl),self.effort)
            lo=torch.maximum(self.effort*(-1.-vc/self.vnl),-self.effort)
            centre=torch.maximum(torch.minimum(torch.zeros_like(hi),hi),lo)
            hi=centre+self.reserve*(hi-centre)
            lo=centre+self.reserve*(lo-centre)
            tau=torch.maximum(torch.minimum(tau,hi),lo)
        self.conditioned_demand.copy_(tau)
        target=torch.where(pos,q+(tau+self.kd*dq)/self.kp.clamp(min=1.),dq+tau/self.kd)
        return (target-self.default)/self.scale
