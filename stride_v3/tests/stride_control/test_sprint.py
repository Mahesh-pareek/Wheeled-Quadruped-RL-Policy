import copy
from types import SimpleNamespace

import torch
from torch import nn

from iterations.stride_control import observations
from iterations.stride_control.policy import HeadingActor
from iterations.stride_control.sprint import SprintAdapter, SprintBlend


class CommandActor(nn.Module):
    def __init__(self, offset=0.):
        super().__init__()
        self.offset = offset

    @torch.jit.export
    def reset(self):
        pass

    def forward(self, obs):
        return obs[:, 15:16].expand(-1,16) + self.offset


def test_guard_uses_observations_recovers_and_resets():
    policy = torch.jit.script(SprintBlend(CommandActor(), CommandActor(10.),
        low=7., high=7.5, innovation_limit=.085, tilt_limit=.3, rate_limit=8.,
        recovery_speed=1.5, recovery_seconds=.06))
    obs = torch.zeros(1,360)
    obs[:, :18:3] = 8.
    obs[:, 38:54:3] = -1.
    torch.testing.assert_close(policy(obs), torch.full((1,16),18.))
    disturbed = obs.clone(); disturbed[:,51] = .4
    torch.testing.assert_close(policy(disturbed), torch.full((1,16),1.5))
    # Cooldown remains active after the disturbance disappears.
    for _ in range(2):
        torch.testing.assert_close(policy(obs), torch.full((1,16),1.5))
    torch.testing.assert_close(policy(obs), torch.full((1,16),18.))
    policy(disturbed); policy.reset()
    assert policy.guard_ticks.item() == 0
    torch.testing.assert_close(policy(obs), torch.full((1,16),18.))
    for speed in (-.5, 0., .8, 1.5):
        disturbed[:, :18:3] = speed
        torch.testing.assert_close(policy(disturbed), torch.full((1,16),speed))


def test_sprint_gate_preserves_baseline_and_advances_inactive_state():
    base = HeadingActor(nn.Linear(372, 16), tau_i=20.0)
    fast = HeadingActor(nn.Linear(372, 16), tau_i=20.0)
    blend = torch.jit.script(SprintBlend(copy.deepcopy(base), copy.deepcopy(fast)))
    with torch.inference_mode():
        for speed, pose, weight in [(5.5, 0, 0), (6.5, 0, .5), (8, 0, 1), (8, .04, 0), (0, 0, 0)]:
            obs = torch.randn(1, 360)
            obs[:, 15] = speed
            obs[:, 357:360] = pose
            base_obs = obs.clone(); base_obs[:, :18:3].clamp_(max=7.0)
            expected = (1-weight)*base(base_obs) + weight*fast(obs)
            torch.testing.assert_close(blend(obs), expected)
        blend.reset()
        assert not blend.baseline.started.item() and not blend.sprint.started.item()


def test_identity_adapter_preserves_sequential_actions_and_reset():
    expert = HeadingActor(nn.Linear(372, 16))
    adapted = torch.jit.script(SprintAdapter(copy.deepcopy(expert)))
    with torch.inference_mode():
        for _ in range(30):
            obs = torch.randn(1, 360)
            torch.testing.assert_close(adapted(obs), expert(obs), rtol=0, atol=0)
        adapted.reset(); expert.reset()
        torch.testing.assert_close(adapted(obs), expert(obs), rtol=0, atol=0)


def test_bounded_sprint_treats_larger_requests_as_its_validated_ceiling():
    policy=torch.jit.script(SprintAdapter(CommandActor(),command_gain=2.,command_ceiling=8.5))
    obs=torch.zeros(1,360)
    for speed,expected in [(0.,0.),(5.,10.),(8.5,17.),(9.5,17.),(20.,17.)]:
        obs[:,:18:3]=speed
        torch.testing.assert_close(policy(obs),torch.full((1,16),expected))


def test_command_calibration_interpolates_and_honors_ceiling():
    policy=torch.jit.script(SprintAdapter(CommandActor(),command_ceiling=8.5,
        command_calibration=[[0.,0.],[7.5,4.85],[8.,6.],[8.5,18.05]]))
    obs=torch.zeros(1,360)
    for command,expected in [(0.,0.),(7.5,4.85),(7.75,5.425),(8.,6.),(8.25,12.025),(8.5,18.05),(20.,18.05)]:
        obs[:,:18:3]=command
        torch.testing.assert_close(policy(obs),torch.full((1,16),expected))


def test_training_yaw_features_match_export_with_tilt(monkeypatch):
    env = SimpleNamespace(num_envs=1, device="cpu", common_step_counter=0, step_dt=.02)
    command = torch.tensor([[8.0, 0.0, 0.0]])
    gyro = torch.tensor([[.1, .3, .12]])
    gravity = torch.tensor([[.2, -.3, -.9327379]])
    env.command_manager = SimpleNamespace(get_command=lambda _:command)
    env.scene = {"robot":SimpleNamespace(data=SimpleNamespace(projected_gravity_b=gravity))}
    monkeypatch.setattr(observations, "measured_gyro", lambda _:gyro)
    exported = HeadingActor(nn.Identity(), tau_i=20, yaw_rate_blend=1)
    obs = torch.randn(1, 360)
    obs[:, 15:18] = command
    obs[:, 33:36] = .25*gyro
    obs[:, 51:54] = gravity
    for step in range(40):
        env.common_step_counter = step
        command[:,2] = .15 if step > 20 else 0
        obs[:,15:18] = command
        expected = observations.heading_feat(env, tau_i=20, yaw_rate_blend=1)
        torch.testing.assert_close(exported(obs)[:,-2:], expected)
