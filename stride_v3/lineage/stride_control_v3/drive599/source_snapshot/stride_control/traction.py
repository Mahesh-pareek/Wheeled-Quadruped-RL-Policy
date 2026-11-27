"""Proprioceptive traction confidence and conservative expert arbitration."""
import torch
from torch import nn


class TractionClassifier(nn.Module):
    def __init__(self, mean, scale):
        super().__init__()
        self.register_buffer('mean',mean)
        self.register_buffer('scale',scale)
        self.network=nn.Sequential(nn.Linear(228,64),nn.ELU(),nn.Linear(64,32),nn.ELU(),nn.Linear(32,1))

    def forward(self,obs):
        features=((obs[:,18:246]-self.mean)/self.scale).clamp(-10.,10.)
        return self.network(features).sigmoid()


class TractionPolicy(nn.Module):
    def __init__(self, baseline, robust, sprint, classifiers, threshold=.995, warmup_s=1.5,
                 noise_fallback=False, reset_on_backfill=False, terrain_low=3., terrain_high=5.,
                 low_grip_cap=8.):
        super().__init__()
        self.baseline,self.robust,self.sprint=baseline,robust,sprint
        self.classifiers=nn.ModuleList(classifiers)
        self.threshold=float(threshold)
        self.warmup_ticks=int(warmup_s/.02)
        self.noise_fallback=bool(noise_fallback)
        self.reset_on_backfill=bool(reset_on_backfill)
        if not 0.<=terrain_low<terrain_high:raise ValueError('Invalid terrain gate')
        self.terrain_low=float(terrain_low);self.terrain_high=float(terrain_high)
        if not 0.<low_grip_cap<=8.:raise ValueError('Invalid low-grip ceiling')
        self.low_grip_cap=float(low_grip_cap)
        self.register_buffer('age',torch.zeros(1))
        self.register_buffer('confidence_ticks',torch.zeros(1))
        self.register_buffer('sprint_weight',torch.zeros(1))
        self.register_buffer('guard_ticks',torch.zeros(1))
        self.register_buffer('noisy_ticks',torch.zeros(1))
        self.register_buffer('traction_score',torch.zeros(1))

    @torch.jit.export
    def reset(self):
        self.baseline.reset();self.robust.reset();self.sprint.reset()
        self.age.zero_();self.confidence_ticks.zero_();self.sprint_weight.zero_();self.guard_ticks.zero_()
        self.noisy_ticks.zero_()
        self.traction_score.zero_()

    def forward(self,obs):
        if self.reset_on_backfill:
            backfilled=True
            offset=0
            for width in [3,3,3,16,16,16,3]:
                block=obs[:,offset:offset+6*width].reshape(6,width)
                backfilled=backfilled and bool(torch.all(block==block[-1:]))
                offset+=6*width
            if backfilled:self.reset()
        self.age.add_(1.)
        confidence=torch.ones_like(self.age)
        for classifier in self.classifiers:
            confidence=torch.minimum(confidence,classifier(obs).reshape(-1))
        self.traction_score.mul_(.96).add_(.04*confidence)
        self.confidence_ticks.copy_(torch.where(confidence>self.threshold,self.confidence_ticks+1.,0.))
        gravity=obs[:,36:54].reshape(-1,6,3)
        gyro=obs[:,18:36].reshape(-1,6,3)/.25
        pred=gravity[:,:-1]+.02*torch.cross(gravity[:,:-1],gyro[:,:-1],dim=2)
        innovation=(pred-gravity[:,1:]).square().sum(2).sqrt().amax(1)
        tilt=gravity[:,-1,:2].square().sum(1).sqrt()
        rate=gyro[:,-1,:2].square().sum(1).sqrt()
        unsafe=(innovation>.085)|(tilt>.3)|(rate>8.)
        self.noisy_ticks.copy_(torch.where(innovation>.10,150.,(self.noisy_ticks-1.).clamp(min=0.)))
        self.guard_ticks.copy_(torch.where(unsafe,150.,(self.guard_ticks-1.).clamp(min=0.)))
        eligible=(self.age>self.warmup_ticks)&(self.confidence_ticks>=25.)&(self.guard_ticks==0.)
        self.sprint_weight.copy_(torch.where(eligible,(self.sprint_weight+.1).clamp(max=1.),
                                            (self.sprint_weight-.2).clamp(min=0.)))
        guarded=self.guard_ticks>0.
        base_obs=obs.clone();base_obs[:,:18:3].clamp_(max=7.)
        if self.noise_fallback:
            base_obs[:,:18:3]=torch.minimum(base_obs[:,:18:3],torch.where(self.noisy_ticks>0.,5.5,7.).reshape(-1,1))
        robust_obs=obs.clone()
        grip_ceiling=torch.where(self.traction_score>.6,8.,self.low_grip_cap)
        ceiling=torch.minimum(grip_ceiling,torch.where(guarded,5.5,8.))
        robust_obs[:,:18:3]=torch.minimum(robust_obs[:,:18:3],ceiling.reshape(-1,1))
        base=self.baseline(base_obs)
        robust=self.robust(robust_obs)
        sprint=self.sprint(obs)
        speed=obs[:,15:16]
        terrain_fraction=((speed-self.terrain_low)/(self.terrain_high-self.terrain_low)).clamp(0.,1.)
        terrain_fraction=terrain_fraction.square()*(3.-2.*terrain_fraction)
        fast_fraction=((speed-7.)/.5).clamp(0.,1.)
        fast_fraction=fast_fraction.square()*(3.-2.*fast_fraction)*self.sprint_weight.reshape(-1,1)
        pose_fraction=(1.-obs[:,357:360].abs().amax(1,keepdim=True)/.03).clamp(0.,1.)
        fast=(1.-fast_fraction)*robust+fast_fraction*sprint
        w=terrain_fraction*pose_fraction
        if self.noise_fallback:w=w*(self.noisy_ticks==0.).float().reshape(-1,1)
        return (1.-w)*base+w*fast
