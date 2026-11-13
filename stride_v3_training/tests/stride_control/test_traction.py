import copy
import pytest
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


class ObservedConfidence(nn.Module):
    def forward(self,x):
        return x[:,54:55]


def observation(speed):
    x=torch.zeros(1,360);x[:,:18:3]=speed;x[:,38:54:3]=-1.
    return x


@pytest.mark.parametrize('sprint_rise', [.1, .025])
def test_traction_requires_unanimity_warmup_and_resets(sprint_rise):
    policy=torch.jit.script(TractionPolicy(FixedActor(1),FixedActor(2),FixedActor(3),
        [FixedConfidence(1),FixedConfidence(1),FixedConfidence(1)],sprint_rise=sprint_rise))
    x=observation(8.)
    for _ in range(75):torch.testing.assert_close(policy(x),torch.full((1,16),2.))
    for _ in range(41):policy(x)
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


def test_filtered_gate_tolerates_periodic_confidence_dips_and_resets():
    policy=torch.jit.script(TractionPolicy(FixedActor(1),FixedActor(2),FixedActor(3),
        [ObservedConfidence()],threshold=.9,filtered_confidence=True))
    for i in range(200):
        x=observation(8.);x[:,54]=.98 if i%2 else 1.;result=policy(x)
    torch.testing.assert_close(result,torch.full((1,16),3.))
    x[:,54]=0.
    for _ in range(30):result=policy(x)
    torch.testing.assert_close(result,torch.full((1,16),2.))
    policy.reset();assert policy.sprint_score.item()==0. and policy.traction_score.item()==0.


def test_new_sprint_classifier_does_not_raise_preserved_grip_ceiling():
    policy=torch.jit.script(TractionPolicy(FixedActor(1),CommandEcho(),FixedActor(3),
        [FixedConfidence(.8)],grip_classifiers=[FixedConfidence(0.)],
        threshold=.9,filtered_confidence=True,low_grip_cap=5.5))
    for _ in range(200):result=policy(observation(8.))
    torch.testing.assert_close(result,torch.full((1,16),5.5))
    assert policy.sprint_score.item()>.79 and policy.traction_score.item()==0.


@pytest.mark.parametrize('speed',[7.5,8.5])
def test_active_gait_envelope_keeps_low_speed_and_large_disturbance_guards(speed):
    policy=torch.jit.script(TractionPolicy(FixedActor(1),FixedActor(2),FixedActor(3),
        [FixedConfidence(1.)],sprint_guard_tilt=.33,sprint_guard_rate=9.5))
    x=observation(speed)
    for _ in range(100):policy(x)
    gait=x.clone();gait[:,33]=8.5*.25
    policy(gait)
    assert policy.guard_ticks.item()==0.
    disturbed=gait.clone();disturbed[:,33]=10.*.25
    policy(disturbed)
    assert policy.guard_ticks.item()==150.
    policy.reset()
    low=gait.clone();low[:,:18:3]=5.
    policy(low)
    assert policy.guard_ticks.item()==150.


def test_recovery_reduces_terrain_speed_without_changing_low_commands():
    policy=torch.jit.script(TractionPolicy(FixedActor(1),CommandEcho(),FixedActor(3),
        [FixedConfidence(0.)],recovery_forward_cap=4.))
    x=observation(8.5);x[:,51]=.4
    torch.testing.assert_close(policy(x),torch.full((1,16),4.))
    x=observation(2.)
    torch.testing.assert_close(policy(x),torch.ones(1,16))


def test_baseline_recovery_switch_is_scriptable_and_preserves_low_speed_commands():
    policy=torch.jit.script(TractionPolicy(CommandEcho(),FixedActor(2),FixedActor(3),
        [FixedConfidence(0.)],recovery_forward_cap=3.5,recovery_use_baseline=True))
    x=observation(8.5)
    torch.testing.assert_close(policy(x),torch.full((1,16),2.))
    x[:,51]=.4
    torch.testing.assert_close(policy(x),torch.full((1,16),3.5))
    torch.testing.assert_close(policy(observation(2.)),torch.full((1,16),2.))
    policy.reset()
    torch.testing.assert_close(policy(observation(8.5)),torch.full((1,16),2.))


def test_dedicated_recovery_respects_command_cap_pose_noise_and_reset():
    policy=torch.jit.script(TractionPolicy(FixedActor(1),FixedActor(2),FixedActor(3),
        [FixedConfidence(0.)],recovery=CommandEcho(),recovery_forward_cap=3.5,
        recovery_min_speed=3.,noise_fallback=True))
    x=observation(8.5)
    torch.testing.assert_close(policy(x),torch.full((1,16),2.))
    # Consistent tilted gravity activates the physical guard without sensor-noise fallback.
    x[:,36:54]=torch.tensor([.4,0.,-.9165]).repeat(6)
    torch.testing.assert_close(policy(x),torch.full((1,16),3.5))
    torch.testing.assert_close(policy(observation(2.)),torch.ones(1,16))
    pose=x.clone();pose[:,357]=-.1
    torch.testing.assert_close(policy(pose),torch.ones(1,16))
    noisy=x.clone();noisy[:,51]=.8
    torch.testing.assert_close(policy(noisy),torch.ones(1,16))
    policy.reset()
    torch.testing.assert_close(policy(observation(8.5)),torch.full((1,16),2.))


def test_recovery_confidence_detects_roughness_before_large_tilt_and_holds():
    policy=torch.jit.script(TractionPolicy(FixedActor(1),FixedActor(2),FixedActor(3),
        [ObservedConfidence()],threshold=.9,filtered_confidence=True,
        recovery=FixedActor(4),recovery_confidence_threshold=.35))
    x=observation(8.5);x[:,54]=.1
    for _ in range(84):torch.testing.assert_close(policy(x),torch.full((1,16),2.))
    torch.testing.assert_close(policy(x),torch.full((1,16),4.))
    assert policy.guard_ticks.item()==0. and policy.recovery_hold_ticks.item()==150.
    x[:,54]=1.
    for _ in range(100):torch.testing.assert_close(policy(x),torch.full((1,16),4.))
    assert policy.sprint_weight.item()==0.
    for _ in range(100):policy(x)
    torch.testing.assert_close(policy(x),torch.full((1,16),3.))
    policy.reset()
    assert policy.recovery_hold_ticks.item()==0. and policy.recovery_score_ticks.item()==0.
