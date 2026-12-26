import copy

import pytest
import torch
from torch import nn

from iterations.stride_control.policy import (
    HeadingActor, ReflectedActor, heading_update, reflection_maps, restore_heading,
)


@pytest.mark.parametrize("heading", [False, True])
def test_reflection_is_an_involution_and_preserves_forward_motion(heading):
    op, os, ap, ass = reflection_maps(heading)
    x = torch.randn(8, len(op))
    a = torch.randn(8, 16)
    torch.testing.assert_close((x[:, op] * os)[:, op] * os, x)
    torch.testing.assert_close((a[:, ap] * ass)[:, ap] * ass, a)
    assert os[15:18].tolist() == [1.0, -1.0, -1.0]
    assert os[33:36].tolist() == [-1.0, 1.0, -1.0]
    assert ap.tolist() == [4, 5, 6, 7, 0, 1, 2, 3, 12, 13, 14, 15, 8, 9, 10, 11]


@pytest.mark.parametrize("heading", [False, True])
def test_exact_symmetry_of_export(heading):
    op, os, ap, ass = reflection_maps(heading)
    core = nn.Sequential(nn.Linear(len(op), 32), nn.ELU(), nn.Linear(32, 16))
    actor = ReflectedActor(core, heading, 0.5)
    x = torch.randn(32, len(op))
    torch.testing.assert_close(actor(x[:, op] * os), actor(x)[:, ap] * ass)


def test_restore_retains_entire_speed_actor_when_heading_is_zero():
    base, donor = {}, {}
    for name, width, added in (("actor_state_dict", 360, 12), ("critic_state_dict", 414, 2)):
        base[name] = {"mlp.0.weight": torch.randn(32, width), "mlp.0.bias": torch.randn(32)}
        donor[name] = {"mlp.0.weight": torch.randn(32, width + added), "mlp.0.bias": torch.randn(32)}
    original = copy.deepcopy(base)
    restored = restore_heading(base, donor)
    for name, width in (("actor_state_dict", 360), ("critic_state_dict", 414)):
        x = torch.randn(20, width)
        extra = restored[name]["mlp.0.weight"].shape[1] - width
        expected = torch.nn.functional.linear(x, base[name]["mlp.0.weight"], base[name]["mlp.0.bias"])
        actual = torch.nn.functional.linear(torch.cat([x, torch.zeros(20, extra)], -1),
                                            restored[name]["mlp.0.weight"], restored[name]["mlp.0.bias"])
        torch.testing.assert_close(actual, expected)
        torch.testing.assert_close(base[name]["mlp.0.weight"], original[name]["mlp.0.weight"])


def observations():
    x = torch.zeros(1, 360)
    x[:, 0:18:3] = 5.5
    x[:, 35] = 0.025
    x[:, 54] = 0.01
    return x


def test_integrator_accumulates_bias_and_clips_without_nan():
    integral, filtered = torch.zeros(1), torch.zeros(1)
    for _ in range(1000):
        integral, filtered = heading_update(integral, filtered, torch.tensor([0.1]), 0.02, 0.0, 0.5)
    torch.testing.assert_close(integral, torch.tensor([1.5]))
    torch.testing.assert_close(filtered, torch.tensor([0.1]))


def test_script_save_load_reset_and_gyro_plateau(tmp_path):
    module = HeadingActor(nn.Linear(372, 16), tau_i=20.0)
    scripted = torch.jit.script(copy.deepcopy(module))
    x = observations()
    for _ in range(40):
        torch.testing.assert_close(scripted(x), module(x))
    assert module.integral.item() > 0.07
    path = tmp_path / "policy.pt"
    scripted.save(str(path))
    restored = torch.jit.load(str(path))
    torch.testing.assert_close(scripted(x), restored(x))
    restored.reset()
    fresh = HeadingActor(copy.deepcopy(module.core), tau_i=20.0)
    torch.testing.assert_close(restored(x), fresh(x))
    backfilled = x.clone()
    start = 0
    for width in [3, 3, 3, 16, 16, 16, 3]:
        block = backfilled[:, start:start + 6 * width].reshape(6, width)
        block[:] = block[-1:].clone()
        start += 6 * width
    restored(backfilled)
    assert restored.integral.item() < 0.003


def test_stateful_batch_rejected_and_stop_clears_memory():
    module = HeadingActor(nn.Linear(372, 16), reset_when_stopped=True)
    with pytest.raises(ValueError):
        module(torch.zeros(2, 360))
    x = observations()
    for _ in range(10):
        module(x)
    assert module.integral.item() > 0
    x[:, 0:18] = 0
    module(x)
    assert module.integral.item() == 0
    assert module.filtered.item() == 0
