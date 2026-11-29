import copy

import pytest
import torch
from torch import nn

from iterations.stride_control.policy import HeadingActor, PoseControlPolicy, SpeedControlPolicy


def test_mixture_preserves_expert_endpoints_and_advances_both_states(tmp_path):
    fast = HeadingActor(nn.Linear(372, 16), tau_i=20.0)
    control = HeadingActor(nn.Linear(372, 16), tau_i=4.0)
    mixture = SpeedControlPolicy(copy.deepcopy(fast), copy.deepcopy(control))
    scripted = torch.jit.script(copy.deepcopy(mixture))
    with torch.inference_mode():
        for speed in [0.0, 1.0, 1.5, 2.25, 3.0, 7.0, 0.0, 7.0]:
            observation = torch.randn(1, 360)
            observation[:, 15] = speed
            observation[:, 16] = 0.0
            a_fast, a_control = fast(observation), control(observation)
            actual = mixture(observation)
            torch.testing.assert_close(scripted(observation), actual)
            if speed <= 1.5:
                torch.testing.assert_close(actual, a_control, rtol=0, atol=0)
            elif speed >= 3.0:
                torch.testing.assert_close(actual, a_fast, rtol=0, atol=0)
            else:
                torch.testing.assert_close(actual, (a_fast + a_control) / 2)
        scripted.reset()
        fast.reset()
        control.reset()
        path = tmp_path / "mixture.pt"
        scripted.save(str(path))
        restored = torch.jit.load(str(path))
        torch.testing.assert_close(restored(observation), fast(observation), rtol=0, atol=0)


@pytest.mark.parametrize("low,high", [(3, 1), (-1, 3), (2, 2)])
def test_invalid_gate_rejected(low, high):
    with pytest.raises(ValueError):
        SpeedControlPolicy(nn.Identity(), nn.Identity(), low, high)


def test_pose_gate_preserves_nominal_and_pose_endpoints():
    nominal = HeadingActor(nn.Linear(372, 16), tau_i=20.0)
    pose = HeadingActor(nn.Linear(372, 16))
    policy = PoseControlPolicy(copy.deepcopy(nominal), copy.deepcopy(pose), crouch_only=True)
    scripted = torch.jit.script(copy.deepcopy(policy))
    with torch.inference_mode():
        for command, weight in [([0, 0, 0], 0), ([0.03, 0, 0], 0), ([-0.03, 0, 0], 0.5), ([0, -0.08, 0], 1), ([0, 0, 0.1], 1)]:
            observation = torch.randn(1, 360)
            observation[:, 357:360] = torch.tensor(command)
            expected = (1 - weight) * nominal(observation) + weight * pose(observation)
            torch.testing.assert_close(policy(observation), expected)
            torch.testing.assert_close(scripted(observation), expected)
        scripted.reset()
        assert not scripted.nominal.started.item() and not scripted.pose.started.item()
