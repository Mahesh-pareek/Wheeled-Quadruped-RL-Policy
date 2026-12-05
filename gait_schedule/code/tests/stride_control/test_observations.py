from types import SimpleNamespace

import torch

from iterations.stride_control import observations
from iterations.stride_control.policy import HeadingActor


def test_training_features_match_deployment_and_reset_only_selected_environments(monkeypatch):
    env = SimpleNamespace(num_envs=2, device="cpu", common_step_counter=0, step_dt=0.02)
    cmd = torch.tensor([[5.5, 0.0, 0.0], [5.5, 0.0, 0.0]])
    env.command_manager = SimpleNamespace(get_command=lambda _: cmd)
    gyro = torch.tensor([[0.0, 0.0, 0.1], [0.0, 0.0, 0.2]])
    monkeypatch.setattr(observations, "measured_gyro", lambda _: gyro)
    deployed = HeadingActor(torch.nn.Identity())
    x = torch.zeros(1, 360)
    x[:, 15:18] = cmd[0]
    x[:, 35] = gyro[0, 2] * 0.25
    for step in range(25):
        env.common_step_counter = step
        expected = observations.heading_feat(env)
        actual = deployed(x)[:, -2:]
        torch.testing.assert_close(actual[0], expected[0])
        torch.testing.assert_close(observations.heading_feat(env), expected)
    preserved = expected[1].clone()
    observations.reset_filters(env, torch.tensor([0]))
    reset = observations.heading_feat(env)
    torch.testing.assert_close(reset[1], preserved)
    deployed.reset()
    torch.testing.assert_close(deployed(x)[0, -2:], reset[0])
