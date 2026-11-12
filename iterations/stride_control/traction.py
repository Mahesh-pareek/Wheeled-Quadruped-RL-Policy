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
                 low_grip_cap=8., filtered_confidence=False, grip_classifiers=None, sprint_rise=.1,
                 sprint_guard_tilt=.3, sprint_guard_rate=8., recovery_forward_cap=5.5,
                 sprint_guard_innovation=.085, recovery_use_baseline=False, recovery=None,
                 recovery_min_speed=7., recovery_confidence_threshold=0.,
                 low_speed_recovery_rate=0.):
        super().__init__()
        self.baseline,self.robust,self.sprint=baseline,robust,sprint
        self.classifiers=nn.ModuleList(classifiers)
        self.grip_classifiers=nn.ModuleList(grip_classifiers or [])
        self.recovery_experts=nn.ModuleList([] if recovery is None else [recovery])
        if not 0. <= recovery_min_speed <= 7.:
            raise ValueError('Invalid recovery activation speed')
        self.recovery_min_speed=float(recovery_min_speed)
        if not 0. <= recovery_confidence_threshold < threshold:
            raise ValueError('Recovery confidence must be below sprint confidence')
        self.recovery_confidence_threshold=float(recovery_confidence_threshold)
        if low_speed_recovery_rate < 0.:
            raise ValueError('Recovery rate threshold must be nonnegative')
        self.low_speed_recovery_rate=float(low_speed_recovery_rate)
        self.filtered_confidence=bool(filtered_confidence)
        self.threshold=float(threshold)
        if not 0. < sprint_rise <= 1.:
            raise ValueError('Invalid sprint entry blend rate')
        self.sprint_rise=float(sprint_rise)
        if not .3 <= sprint_guard_tilt <= .4 or not 8. <= sprint_guard_rate <= 12.:
            raise ValueError('Invalid active sprint disturbance envelope')
        self.sprint_guard_tilt=float(sprint_guard_tilt)
        self.sprint_guard_rate=float(sprint_guard_rate)
        if not .085 <= sprint_guard_innovation <= .1:
            raise ValueError('Invalid active sprint orientation innovation limit')
        self.sprint_guard_innovation=float(sprint_guard_innovation)
        if not 0. < recovery_forward_cap <= 5.5:
            raise ValueError('Invalid recovery forward ceiling')
        self.recovery_forward_cap=float(recovery_forward_cap)
        self.recovery_use_baseline=bool(recovery_use_baseline)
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
        self.register_buffer('sprint_score',torch.zeros(1))
        self.register_buffer('recovery_score_ticks',torch.zeros(1))
        self.register_buffer('recovery_hold_ticks',torch.zeros(1))

    @torch.jit.export
    def reset(self):
        self.baseline.reset();self.robust.reset();self.sprint.reset()
        for recovery in self.recovery_experts:recovery.reset()
        self.age.zero_();self.confidence_ticks.zero_();self.sprint_weight.zero_();self.guard_ticks.zero_()
        self.noisy_ticks.zero_()
        self.traction_score.zero_()
        self.sprint_score.zero_()
        self.recovery_score_ticks.zero_();self.recovery_hold_ticks.zero_()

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
        grip_confidence=confidence
        if len(self.grip_classifiers)>0:
            grip_confidence=torch.ones_like(self.age)
            for grip_classifier in self.grip_classifiers:
                grip_confidence=torch.minimum(grip_confidence,grip_classifier(obs).reshape(-1))
        self.traction_score.mul_(.96).add_(.04*grip_confidence)
        self.sprint_score.mul_(.96).add_(.04*confidence)
        gate_confidence=self.sprint_score if self.filtered_confidence else confidence
        self.confidence_ticks.copy_(torch.where(gate_confidence>self.threshold,self.confidence_ticks+1.,0.))
        gravity=obs[:,36:54].reshape(-1,6,3)
        gyro=obs[:,18:36].reshape(-1,6,3)/.25
        pred=gravity[:,:-1]+.02*torch.cross(gravity[:,:-1],gyro[:,:-1],dim=2)
        innovation=(pred-gravity[:,1:]).square().sum(2).sqrt().amax(1)
        tilt=gravity[:,-1,:2].square().sum(1).sqrt()
        rate=gyro[:,-1,:2].square().sum(1).sqrt()
        active_sprint=(self.sprint_weight>.5)&(gate_confidence>self.threshold)&(obs[:,15]>=7.5)
        tilt_limit=torch.where(active_sprint,self.sprint_guard_tilt,.3)
        rate_limit=torch.where(active_sprint,self.sprint_guard_rate,8.)
        innovation_limit=torch.where(active_sprint,self.sprint_guard_innovation,.085)
        unsafe=(innovation>innovation_limit)|(tilt>tilt_limit)|(rate>rate_limit)
        self.noisy_ticks.copy_(torch.where(innovation>.10,150.,(self.noisy_ticks-1.).clamp(min=0.)))
        self.guard_ticks.copy_(torch.where(unsafe,150.,(self.guard_ticks-1.).clamp(min=0.)))
        early_recovery=(obs[:,15]>self.recovery_min_speed)&(obs[:,15]<=7.)&(rate>self.low_speed_recovery_rate)
        if self.low_speed_recovery_rate>0. and len(self.recovery_experts)>0:
            self.recovery_hold_ticks.copy_(torch.where(early_recovery,150.,self.recovery_hold_ticks))
        if len(self.recovery_experts)>0 and self.recovery_confidence_threshold>0.:
            rejected=(self.age>self.warmup_ticks)&(self.sprint_score<self.recovery_confidence_threshold)&(obs[:,15]>self.recovery_min_speed)
            self.recovery_score_ticks.copy_(torch.where(rejected,self.recovery_score_ticks+1.,0.))
            self.recovery_hold_ticks.copy_(torch.where(self.recovery_score_ticks>=10.,150.,(self.recovery_hold_ticks-1.).clamp(min=0.)))
        eligible=(self.age>self.warmup_ticks)&(self.confidence_ticks>=25.)&(self.guard_ticks==0.)&(self.recovery_hold_ticks==0.)
        self.sprint_weight.copy_(torch.where(eligible,(self.sprint_weight+self.sprint_rise).clamp(max=1.),
                                            (self.sprint_weight-.2).clamp(min=0.)))
        guarded=self.guard_ticks>0.
        base_obs=obs.clone();base_obs[:,:18:3].clamp_(max=7.)
        recovery_baseline=guarded&(obs[:,15]>7.)
        if self.recovery_use_baseline:
            base_obs[:,:18:3]=torch.minimum(base_obs[:,:18:3],
                torch.where(recovery_baseline,self.recovery_forward_cap,7.).reshape(-1,1))
        if self.noise_fallback:
            base_obs[:,:18:3]=torch.minimum(base_obs[:,:18:3],torch.where(self.noisy_ticks>0.,5.5,7.).reshape(-1,1))
        robust_obs=obs.clone()
        grip_ceiling=torch.where(self.traction_score>.6,8.,self.low_grip_cap)
        ceiling=torch.minimum(grip_ceiling,torch.where(guarded,self.recovery_forward_cap,8.))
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
        if self.recovery_use_baseline:w=w*(~recovery_baseline).float().reshape(-1,1)
        if self.noise_fallback:w=w*(self.noisy_ticks==0.).float().reshape(-1,1)
        result=(1.-w)*base+w*fast
        for recovery in self.recovery_experts:
            recovery_obs=obs.clone()
            recovery_obs[:,:18:3].clamp_(max=self.recovery_forward_cap)
            recovery_action=recovery(recovery_obs)
            recovery_selected=guarded|(self.recovery_hold_ticks>0.)
            recovery_weight=(recovery_selected&(speed.reshape(-1)>self.recovery_min_speed)).float().reshape(-1,1)
            recovery_weight=recovery_weight*pose_fraction
            if self.noise_fallback:
                recovery_weight=recovery_weight*(self.noisy_ticks==0.).float().reshape(-1,1)
            result=(1.-recovery_weight)*result+recovery_weight*recovery_action
        return result
