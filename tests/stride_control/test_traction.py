import copy
import torch
from torch import nn
from iterations.stride_control.traction import TractionPolicy


class FixedActor(nn.Module):
    def __init__(self,value):
        super().__init__();self.value=float(value)

    @torch.jit.export
    def reset(self):
        pass

    def forward(self,x):
        return torch.ones_like(x[:,:16])*self.value


class FixedConfidence(nn.Module):
    def __init__(self,value):
        super().__init__();self.value=float(value)

    def forward(self,x):
        return torch.ones_like(x[:,:1])*self.value


class CommandEcho(nn.Module):
    @torch.jit.export
    def reset(self):
        pass

    def forward(self,x):
        return x[:,15:16].expand(-1,16)


def observation(speed):
    x=torch.zeros(1,360);x[:,:18:3]=speed;x[:,38:54:3]=-1.
    return x


def test_traction_requires_unanimity_warmup_and_resets():
    policy=torch.jit.script(TractionPolicy(FixedActor(1),FixedActor(2),FixedActor(3),
        [FixedConfidence(1),FixedConfidence(1),FixedConfidence(1)]))
    x=observation(8.)
    for _ in range(75):torch.testing.assert_close(policy(x),torch.full((1,16),2.))
    for _ in range(11):policy(x)
    torch.testing.assert_close(policy(x),torch.full((1,16),3.))
    bad=x.clone();bad[:,51]=.4
    for _ in range(5):policy(bad)
    torch.testing.assert_close(policy(bad),torch.full((1,16),2.))
    policy.reset()
    assert policy.age.item()==0 and policy.guard_ticks.item()==0
    torch.testing.assert_close(policy(x),torch.full((1,16),2.))
    dissent=torch.jit.script(TractionPolicy(FixedActor(1),FixedActor(2),FixedActor(3),
        [FixedConfidence(1),FixedConfidence(.9),FixedConfidence(1)]))
    for _ in range(200):torch.testing.assert_close(dissent(x),torch.full((1,16),2.))


def test_traction_preserves_low_commands_and_explicit_pose():
    policy=torch.jit.script(TractionPolicy(FixedActor(1),FixedActor(2),FixedActor(3),[FixedConfidence(1)]))
    for speed in [-.5,0.,.8,1.5,2.5,3.]:
        torch.testing.assert_close(policy(observation(speed)),torch.ones(1,16))
    x=observation(8.);x[:,357]=-.1
    for _ in range(200):torch.testing.assert_close(policy(x),torch.ones(1,16))


def test_noise_fallback_and_backfill_reset_all_gate_state():
    policy=torch.jit.script(TractionPolicy(FixedActor(1),FixedActor(2),FixedActor(3),
        [FixedConfidence(1)],noise_fallback=True,reset_on_backfill=True))
    x=observation(8.);x[:,54]=.01  # Chronological history differs from reset backfill.
    for _ in range(90):policy(x)
    assert policy.sprint_weight.item()==1.
    noisy=x.clone();noisy[:,51]=.2
    torch.testing.assert_close(policy(noisy),torch.ones(1,16))
    assert policy.noisy_ticks.item()==150.
    torch.testing.assert_close(policy(observation(8.)),torch.full((1,16),2.))
    assert policy.age.item()==1. and policy.noisy_ticks.item()==0.


def test_low_traction_limits_robust_command_until_confidence_accumulates():
    low=torch.jit.script(TractionPolicy(FixedActor(1),CommandEcho(),FixedActor(3),
        [FixedConfidence(0)],low_grip_cap=5.5))
    x=observation(8.)
    for _ in range(200):torch.testing.assert_close(low(x),torch.full((1,16),5.5))
    high=torch.jit.script(TractionPolicy(FixedActor(1),CommandEcho(),FixedActor(3),
        [FixedConfidence(1)],low_grip_cap=5.5))
    for _ in range(20):torch.testing.assert_close(high(x),torch.full((1,16),5.5))
    for _ in range(5):high(x)
    torch.testing.assert_close(high(x),torch.full((1,16),8.))
    high.reset();assert high.traction_score.item()==0.
