from types import SimpleNamespace

import pytest
import torch
from torch import nn

from iterations.stride_control.regularizer import PriorRegularizer


class Actor(nn.Module):
    obs_normalization = False
    obs_groups = ["actor"]

    def __init__(self):
        super().__init__()
        self.mlp = nn.Sequential(nn.Linear(372, 32), nn.ELU(), nn.Linear(32, 16))


@pytest.mark.parametrize("groups", [["actor"], ("actor",)])
def test_prior_is_frozen_and_penalizes_drift_with_actor_gradients(groups):
    actor = Actor()
    actor.obs_groups = groups
    prior = PriorRegularizer(actor, anchor=1.0, symmetry=0.0)
    batch = SimpleNamespace(observations={"actor": torch.randn(12, 372)})
    assert prior.compute_loss(actor, batch, 12).item() == 0.0
    with torch.no_grad():
        actor.mlp[-1].bias.add_(1.0)
    loss = prior.compute_loss(actor, batch, 12)
    assert loss.item() > 0.0
    loss.backward()
    assert actor.mlp[-1].bias.grad.abs().sum() > 0
    assert all(p.grad is None and not p.requires_grad for p in prior.teacher.parameters())


def test_symmetry_gradient_is_finite_and_original_sample_count_is_respected():
    actor = Actor()
    prior = PriorRegularizer(actor, anchor=0.0, symmetry=1.0)
    x = torch.randn(8, 372)
    x[4:] = float("nan")
    batch = SimpleNamespace(observations={"actor": x})
    loss = prior.compute_loss(actor, batch, 4)
    assert torch.isfinite(loss) and loss > 0
    loss.backward()
    assert all(torch.isfinite(p.grad).all() for p in actor.parameters())
