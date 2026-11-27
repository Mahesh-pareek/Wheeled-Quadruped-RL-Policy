import copy

import torch

from iterations.stride_control.policy import TurnGainActor, add_integral_gain, build_mlp


def test_gain_schedule_matches_fixed_gain_at_endpoints_and_preserves_straight_commands():
    state = {"actor_state_dict": {"mlp.0.weight": torch.randn(16, 372), "mlp.0.bias": torch.randn(16)}}
    low, high = copy.deepcopy(state), copy.deepcopy(state)
    add_integral_gain(low, 6)
    add_integral_gain(high, 18)
    low_mlp, high_mlp = build_mlp(low["actor_state_dict"], "elu"), build_mlp(high["actor_state_dict"], "elu")
    scheduled = TurnGainActor(low_mlp, 6, 18)
    x = torch.randn(8, 372)
    x[:, 2:18:3] = 0
    torch.testing.assert_close(scheduled(x), low_mlp(x))
    for sign in (-1, 1):
        x[:, 2:18:3] = sign * 0.5
        torch.testing.assert_close(scheduled(x), high_mlp(x), rtol=1e-4, atol=2e-5)
    scripted = torch.jit.script(copy.deepcopy(scheduled))
    torch.testing.assert_close(scripted(x), scheduled(x))
