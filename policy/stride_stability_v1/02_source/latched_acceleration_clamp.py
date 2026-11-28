"""Intersect target bounds over the 20ms hold plus5ms action delay.

Constant joint-acceleration prediction is an approximation, not a guarantee under
contact impulses. Current bounds always take priority if the intersection is empty.
"""
import torch
from blocks import Clamp
class LatchedAccelerationClamp(Clamp):
    def __init__(self,inner,c,horizon:float=.025):
        super().__init__(inner,c,1.0);self.horizon=horizon
        self.register_buffer("fast_seen",torch.zeros(1))
    def forward(self,obs:torch.Tensor)->torch.Tensor:
        o=obs.clone();o[:,self.o_act:self.o_end]=self.hist.reshape(1,-1)
        a=self.inner(o);a=torch.where(torch.isfinite(a),a,torch.zeros_like(a))
        self.hist.copy_(torch.cat([self.hist[1:],torch.clamp(a[0:1],-100.,100.)],0))
        q=self.default+obs[:,134:150];dq=obs[:,230:246]/self.jv_scale
        lo,hi=self.window(dq)
        t=torch.where(self.is_pos,self.default+a*self.scale,a*self.scale)
        t=torch.maximum(torch.minimum(t,self.thi),self.tlo)
        kp=self.kp.clamp(min=1e-6);kd=self.kd.clamp(min=1e-6)
        lower=torch.where(self.is_pos,q+(lo+self.kd*dq)/kp,dq+lo/kd)
        upper=torch.where(self.is_pos,q+(hi+self.kd*dq)/kp,dq+hi/kd)
        self.fast_seen.copy_(torch.maximum(self.fast_seen,(obs[:,15].abs()>=6.5).float()))
        horizon=self.horizon*self.fast_seen.reshape(-1,1)
        acc=(dq-obs[:,198:214]/self.jv_scale)/.04
        future_dq=dq+acc*horizon
        future_q=q+dq*horizon+.5*acc*horizon*horizon
        flo,fhi=self.window(future_dq)
        future_lo=torch.where(self.is_pos,future_q+(flo+self.kd*future_dq)/kp,lower)
        future_hi=torch.where(self.is_pos,future_q+(fhi+self.kd*future_dq)/kp,upper)
        both_lo=torch.maximum(lower,future_lo);both_hi=torch.minimum(upper,future_hi)
        feasible=both_lo<=both_hi
        tmin=torch.where(feasible,both_lo,lower);tmax=torch.where(feasible,both_hi,upper)
        t=torch.maximum(torch.minimum(t,tmax),tmin)
        b=torch.where(self.is_pos,(t-self.default)/self.scale,t/self.scale)
        return a+(b-a)

    @torch.jit.export
    def reset(self):
        self.fast_seen.zero_();self.hist.zero_();self.inner.reset()
